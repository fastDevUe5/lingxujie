#include "LXJCharacter.h"

#include "Animation/AnimSequence.h"
#include "HAL/IConsoleManager.h"
#include "Animation/AnimInstance.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"
#include "LXJCombatComponent.h"
#include "LXJCharacterDef.h"
#include "LXJHealthComponent.h"
#include "LXJInventoryComponent.h"
#include "LXJProgressComponent.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

static constexpr float CharacterHeightCm = 161.0f;

// LXJ-519: the imported player mesh asset is Y-up with +X anatomical right and -Z forward
// (measured in PIE: asset +X -> world -X at yaw 180; asset -Z -> world +Y).  Roll 90 stands it
// up; yaw 90 puts forward (asset -Z) on the capsule's forward axis (+X) and anatomical right
// (asset +X) on the actor's right (+Y).  The previous yaw 180 was measured on the 2026-11-29
// pre-rebuild export (different root orientation) and left the rebuilt world player facing +Y
// sideways since LXJ-487.  The creation base uses roll-only with its own UI yaw.
static const FRotator PlayerBodyRotation(0.f, 90.f, 90.f);

// Default sword (LXJ-487). The model is duplicated from the fixed client's 11210.mod by
// Tools/build_player_weapon.py; the constructor finder below is the hard reference that keeps it
// in a packaged build (a path-only LoadObject is invisible to the cooker).
static const TCHAR* const PlayerSwordPath =
	TEXT("/Game/Moxiang/Skeletal/Characters/m_character_stand/Meshes/SM_PlayerSword.SM_PlayerSword");

// Rebuilt from the current fixed-client extraction (LXJ-487). The constructor's static
// FObjectFinder is not re-run by a Live Coding patch, so BeginPlay resolves the same path again;
// on a fresh editor start the finder and this path are the same asset.
static const TCHAR* const PlayerCharacterMeshPath =
	TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Man.SK_Man");

ALXJCharacter::ALXJCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(42.f, 90.f);

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0.f, 900.f, 0.f);
	Move->JumpZVelocity = 720.f;
	Move->GravityScale = 1.35f;
	Move->AirControl = 0.7f;
	Move->MaxWalkSpeed = WalkSpeed;
	Move->BrakingDecelerationWalking = 2200.f;
	Move->GroundFriction = 8.f;
	Move->MaxStepHeight = 72.f;

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(GetCapsuleComponent());
	CameraBoom->SetRelativeLocation(FVector(0.f, 0.f, 80.f));
	CameraBoom->TargetArmLength = 480.f;
	CameraBoom->SocketOffset = FVector(0.f, 60.f, 10.f);
	CameraBoom->bUsePawnControlRotation = false;
	CameraBoom->bDoCollisionTest = true;
	CameraBoom->ProbeSize = 14.f;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 10.f;
	CameraBoom->bEnableCameraRotationLag = true;
	CameraBoom->CameraRotationLagSpeed = 14.f;
	CameraBoom->SetUsingAbsoluteRotation(true);
	CameraBoom->SetWorldRotation(FRotator(CameraPitch, CameraYaw, 0.f));

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
	FollowCamera->SetFieldOfView(DefaultFieldOfView);

	Combat = CreateDefaultSubobject<ULXJCombatComponent>(TEXT("Combat"));
	Health = CreateDefaultSubobject<ULXJHealthComponent>(TEXT("Health"));
	Health->MaxHealth = 300.f;
	Progress = CreateDefaultSubobject<ULXJProgressComponent>(TEXT("Progress"));
	Progress->SetStatTargets(Health, Combat);
	Inventory = CreateDefaultSubobject<ULXJInventoryComponent>(TEXT("Inventory"));
	Inventory->SetStatTargets(Health, Combat);

	// The player's appearance goes on ACharacter's own Mesh component. Adding a second skeletal
	// component instead left the character with two, the empty inherited one drawn first, and the
	// engine's bounds/socket lookups pointing at the wrong one.
	//
	// The mesh is merged from the client's own parts (m_body01 + hair01 + face01 + hand01 + shoes01,
	// then the default garment 23250 and the default shoes 27250) by Tools/build_character.py; see
	// Docs/NEXT-SESSION.md 277-279.
	//
	// The imported rig lies on its own Y axis, so the mesh needs a roll of 90 to stand up; the
	// yaw in PlayerBodyRotation puts the face on the capsule's forward axis (LXJ-519: 90 on the
	// rebuilt mesh; the earlier 180 was measured on the pre-rebuild export).
	USkeletalMeshComponent* Body = GetMesh();
	if (Body)
	{
		Body->SetupAttachment(GetCapsuleComponent());
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->SetCanEverAffectNavigation(false);
		Body->SetRelativeRotation(PlayerBodyRotation);
		// The mesh's own pivot sits about 80 cm above its lowest point, while the capsule's floor is
		// 90 below its centre, so the mesh drops another 10 cm to put the feet on the ground.
		// The mesh origin is the model origin, which is at the soles, so the mesh hangs from the capsule
		// bottom: half height below the actor. A hard-coded -10 left the character floating (2026-11-29).
		Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);

		// Hard references (not LoadObject) so the cooker keeps the assets: a path-only load is
		// invisible to the reference graph and ships as a missing mesh.
		//
		// The mesh, skeleton and clips come from one four-clip glTF import and reference each other, so the
		// paths follow that import's layout (it nests by the glTF's own folders). Renaming that family onto the
		// older flat names is blocked by the engine - AnimSequence.skeleton and SkeletalMesh.skeleton are
		// read-only - so these are the real paths rather than the pretty ones (2026-11-29).
		static ConstructorHelpers::FObjectFinder<USkeletalMesh> CharacterMeshAsset(
			TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Man.SK_Man"));
		static ConstructorHelpers::FObjectFinder<UAnimSequence> StandAnimation(
			TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Manstand_default.SK_Manstand_default"));
		static ConstructorHelpers::FObjectFinder<UAnimSequence> WalkAnimation(
			TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Manwalk_default.SK_Manwalk_default"));
		static ConstructorHelpers::FObjectFinder<UAnimSequence> RunAnimation(
			TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Manrun_default.SK_Manrun_default"));
		static ConstructorHelpers::FObjectFinder<UAnimSequence> SwordAnimation(
			TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Manm_gum_01.SK_Manm_gum_01"));

		if (CharacterMeshAsset.Succeeded())
		{
			Body->SetSkeletalMesh(CharacterMeshAsset.Object);
		}
		if (StandAnimation.Succeeded())
		{
			Body->SetAnimation(StandAnimation.Object);
		}
		// Assigned in BeginPlay, where a failure can be logged with the asset path that did not load.
		(void)WalkAnimation;
		(void)RunAnimation;
		(void)SwordAnimation;

		// Default sword (LXJ-487): the client attaches the weapon model rigidly to the right-hand
		// bone "Bone_R" with no extra offset (WEAPON_ATTACH_BONENAME_R, AppearanceManager.cpp:2082;
		// EngineObject.cpp:772-778). The model's own placement is baked into the mesh, so the UE
		// attachment is a relative-identity static mesh component under that bone. The finder is
		// only here for the cook reference; BeginPlay creates and attaches the component.
		static ConstructorHelpers::FObjectFinder<UStaticMesh> PlayerSwordAsset(PlayerSwordPath);
		(void)PlayerSwordAsset;
	}
}

void ALXJCharacter::BeginPlay()
{
	Super::BeginPlay();

	// LXJ-487: make the running editor pick up the rebuilt mesh even when Live Coding kept the
	// constructor's old CDO finder value.
	if (USkeletalMeshComponent* Body = GetMesh())
	{
		if (USkeletalMesh* LoadedMesh = LoadObject<USkeletalMesh>(nullptr, PlayerCharacterMeshPath))
		{
			if (Body->GetSkeletalMeshAsset() != LoadedMesh)
			{
				Body->SetSkeletalMesh(LoadedMesh);
			}
		}
		// LXJ-519: Live Coding patches functions but does not re-run the constructor on the
		// existing class default object, so the stand rotation is applied here as well.
		Body->SetRelativeRotation(PlayerBodyRotation);
	}

	// Resolve the four clips once. The constructor's FObjectFinders keep them alive for the cook; these loads
	// are what the state machine uses, and a missing one is named in the log instead of failing silently.
	StandAnimAsset = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Manstand_default.SK_Manstand_default"));
	WalkAnimAsset = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Manwalk_default.SK_Manwalk_default"));
	RunAnimAsset = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Manrun_default.SK_Manrun_default"));
	SwordAnimAsset = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Manm_gum_01.SK_Manm_gum_01"));
	if (SwordAnimAsset)
	{
		SwordLength = FMath::Max(0.3f, SwordAnimAsset->GetPlayLength());
	}
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CLIPS: stand=%s walk=%s run=%s sword=%.2fs"),
		StandAnimAsset ? TEXT("ok") : TEXT("MISSING"),
		WalkAnimAsset ? TEXT("ok") : TEXT("MISSING"),
		RunAnimAsset ? TEXT("ok") : TEXT("MISSING"),
		SwordLength);

	// The stand clip loops so the character breathes instead of freezing in the bind pose.
	if (GetMesh() && GetMesh()->GetSkeletalMeshAsset())
	{
		CurrentAnimAsset = StandAnimAsset;
		if (StandAnimAsset)
		{
			GetMesh()->SetAnimation(StandAnimAsset);
		}
		if (GetMesh()->GetAnimInstance() == nullptr)
		{
			GetMesh()->Play(true);
		}
	}

	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	FollowCamera->SetFieldOfView(DefaultFieldOfView);

	// Start the camera where the PlayerStart points instead of always facing world +X.
	if (AController* OwningController = GetController())
	{
		CameraYaw = OwningController->GetControlRotation().Yaw;
	}
	CameraBoom->SetWorldRotation(FRotator(CameraPitch, CameraYaw, 0.f));

	SpawnLocation = GetActorLocation();
	// Scale and feet offset are derived from the asset. The imported mesh stands on its local Y axis
	// (the component is rolled 90 degrees), so its height is the Y extent; using the Z extent here was
	// the "92.37 cm tall" number and made the 161 cm pawn 294 cm tall, floating above the capsule
	// (measured before the rebuilt mesh: soles 323 cm above the floor, FEET ONCE could not correct it).
	// Body is local to this scope: the block used to name UpdateAnimation's variable, which is not in scope
	// here - the compiler said C2065 undeclared identifier (seen in the Live Coding console, 2026-11-29).
	USkeletalMeshComponent* Body = GetMesh();
	if (Body && Body->GetSkeletalMeshAsset())
	{
		const FBoxSphereBounds BindBounds = Body->GetSkeletalMeshAsset()->GetBounds();
		const float BindHeight = 2.0f * BindBounds.BoxExtent.Y;
		const float SoleOffset = BindBounds.Origin.Y - BindBounds.BoxExtent.Y;
		const float Scale = (BindHeight > 1.0f) ? (CharacterHeightCm / BindHeight) : 1.0f;
		Body->SetRelativeScale3D(FVector(Scale));
		const float RelZ = -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() - SoleOffset * Scale;
		Body->SetRelativeLocation(FVector(0.f, 0.f, RelZ));
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] FEET: bind %.2f cm, scale %.3f, sole %.2f, rel Z %.2f"),
			BindHeight, Scale, SoleOffset, RelZ);

		// LXJ-487 default sword. Relative identity under Bone_R reproduces the client's rigid
		// attachment: the sword's own transform lives in its mesh; the bone owns it afterwards.
		if (UStaticMesh* SwordMesh = LoadObject<UStaticMesh>(nullptr, PlayerSwordPath))
		{
			UStaticMeshComponent* Sword = NewObject<UStaticMeshComponent>(this, TEXT("PlayerSword"));
			Sword->SetStaticMesh(SwordMesh);
			Sword->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Sword->SetGenerateOverlapEvents(false);
			Sword->SetCanEverAffectNavigation(false);
			Sword->RegisterComponent();
			Sword->AttachToComponent(Body, FAttachmentTransformRules::KeepRelativeTransform, TEXT("Bone_R"));
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SWORD: %s attached to %s / Bone_R"),
				*SwordMesh->GetName(), *Body->GetName());
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] SWORD: missing %s"), PlayerSwordPath);
		}
	}

	Health->OnDeath.AddUObject(this, &ALXJCharacter::HandleDeath);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] Player ready at %s (level %d)"), *SpawnLocation.ToCompactString(), Progress->GetLevel());
}

void ALXJCharacter::HandleDeath(AActor* DeadActor, AActor* Killer)
{
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] Player died, respawning at %s"), *SpawnLocation.ToCompactString());
	Health->ResetHealth();
	SetActorLocation(SpawnLocation);
	GetCharacterMovement()->StopMovementImmediately();
}

// PIE-only self-drive, so the "run a lap and swing once" acceptance is a repeatable check instead of a
// sequence of keystrokes that may or may not reach the viewport. Default 0: it stays off unless asked.
static TAutoConsoleVariable<int32> CVarAutoDrive(
	TEXT("LingXuJie.AutoDrive"),
	0,
	TEXT("1 = while playing in the editor, the player character runs forward and swings once."),
	ECVF_Cheat);

void ALXJCharacter::RunAutoDrive(float DeltaSeconds)
{
	if (CVarAutoDrive.GetValueOnGameThread() == 0)
	{
		return;
	}
	UWorld* World = GetWorld();
	if (!World || !World->IsPlayInEditor() || !IsLocallyControlled())
	{
		return;
	}

	AutoDriveElapsed += DeltaSeconds;
	if (AutoDriveElapsed > 4.f)
	{
		return; // finished its lap; stand still so the capture is stable
	}

	// After UpdateMove, so the sprint flag and speed are not overwritten by input handling.
	GetCharacterMovement()->MaxWalkSpeed = SprintSpeed;
	AddMovementInput(GetActorForwardVector(), 1.f);
	bSprinting = true;
	if (!bAutoDriveSwung && AutoDriveElapsed > 2.5f && SwordAnimAsset)
	{
		bAutoDriveSwung = true;
		SwordTimeLeft = SwordLength;
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] AUTODRIVE: swing at %.1fs"), AutoDriveElapsed);
	}
}

void ALXJCharacter::UpdateAnimation(float DeltaSeconds)
{
	USkeletalMeshComponent* Body = GetMesh();
	if (!Body || !Body->GetSkeletalMeshAsset())
	{
		return;
	}

	if (SwordTimeLeft > 0.f)
	{
		SwordTimeLeft = FMath::Max(0.f, SwordTimeLeft - DeltaSeconds);
	}

	const ELXJAnimState State = LXJChooseAnimState(GetVelocity().Size2D(), bSprinting, SwordTimeLeft, WalkSpeed);
	UAnimSequence* Wanted = nullptr;
	switch (State)
	{
	case ELXJAnimState::Sword: Wanted = SwordAnimAsset; break;
	case ELXJAnimState::Run:   Wanted = RunAnimAsset;   break;
	case ELXJAnimState::Walk:  Wanted = WalkAnimAsset;  break;
	default:                   Wanted = StandAnimAsset; break;
	}
	if (!Wanted || Wanted == CurrentAnimAsset)
	{
		return;
	}

	// Only touch the component when the clip changes: PlayAnimation restarts the sequence, so calling it every
	// frame would freeze the character on its first pose.
	Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	Body->PlayAnimation(Wanted, true);
	CurrentAnimAsset = Wanted;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CLIP -> %s (speed %.0f)"), *GetAnimStateName(),
		GetVelocity().Size2D());
}

FString ALXJCharacter::GetAnimStateName() const
{
	if (SwordAnimAsset && CurrentAnimAsset == SwordAnimAsset) { return TEXT("Sword"); }
	if (RunAnimAsset && CurrentAnimAsset == RunAnimAsset) { return TEXT("Run"); }
	if (WalkAnimAsset && CurrentAnimAsset == WalkAnimAsset) { return TEXT("Walk"); }
	if (StandAnimAsset && CurrentAnimAsset == StandAnimAsset) { return TEXT("Stand"); }
	return TEXT("None");
}

void ALXJCharacter::ApplyCreationDef(const FLXJCharacterDef& Definition)
{
	USkeletalMeshComponent* Body = GetMesh();
	if (!Body || !Body->GetSkeletalMeshAsset())
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CHAR: no mesh to apply the creation definition to"));
		return;
	}

	// Same base scale BeginPlay derives, recomputed from the asset so this works whenever it is called.
	const FBoxSphereBounds BindBounds = Body->GetSkeletalMeshAsset()->GetBounds();
	const float BindHeight = 2.0f * BindBounds.BoxExtent.Y;
	const float BaseScale = (BindHeight > 1.0f) ? (CharacterHeightCm / BindHeight) : 1.0f;

	// The .mod model is Y-up and the mesh is rolled 90 degrees, so the model's Y axis is world up: the
	// height slider therefore scales local Y and the build slider scales local X/Z.
	const float HeightScale = BaseScale * Definition.HeightScale();
	const float BuildScale = BaseScale * Definition.BuildScale();
	Body->SetRelativeScale3D(FVector(BuildScale, HeightScale, BuildScale));

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHAR: applied %s -> mesh scale (%.3f, %.3f, %.3f)"),
		*Definition.ToLogString(), BuildScale, HeightScale, BuildScale);
}

void ALXJCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UpdateLandShake(DeltaSeconds);
	ReadDebugShortcuts();
	UpdateLook(DeltaSeconds);
	UpdateJumpAndGlide(DeltaSeconds);
	UpdateDash(DeltaSeconds);
	UpdateMove(DeltaSeconds);
	RunAutoDrive(DeltaSeconds);
	UpdateCombatInput();
	UpdateAnimation(DeltaSeconds);

	if (!bFeetAdjusted)
	{
		USkeletalMeshComponent* FeetMesh = GetMesh();
		if (FeetMesh && FeetMesh->GetSkeletalMeshAsset() && GetWorld() && GetWorld()->TimeSeconds > 0.3f)
		{
			const float FeetZ = FeetMesh->Bounds.Origin.Z - FeetMesh->Bounds.BoxExtent.Z;
			const float CapsuleBottomZ = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			const float Delta = CapsuleBottomZ - FeetZ;
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] FEET ONCE: soles %.1f capsule %.1f delta %+.1f"),
				FeetZ, CapsuleBottomZ, Delta);
			if (FMath::Abs(Delta) > 0.5f && FMath::Abs(Delta) < 200.0f)
			{
				FeetMesh->AddRelativeLocation(FVector(0.0f, 0.0f, Delta));
			}
			bFeetAdjusted = true;
		}
	}
}

void ALXJCharacter::UpdateCombatInput()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !Combat || !Health || Health->IsDead())
	{
		return;
	}

	const FKey Slots[3] = { EKeys::LeftMouseButton, EKeys::One, EKeys::Two };
	for (int32 Index = 0; Index < 3; ++Index)
	{
		const bool bDown = PC->IsInputKeyDown(Slots[Index]) || (Index == 0 && PC->IsInputKeyDown(EKeys::J));
		if (bDown && !bSkillKeysHeld[Index])
		{
			bSkillKeysHeld[Index] = true;

			// Face where the camera looks before swinging: standing still otherwise leaves
			// the actor facing its last movement direction and every sweep misses.
			SetActorRotation(FRotator(0.f, CameraYaw, 0.f));
			if (Combat->TryUse(Index))
			{
				UE_LOG(LogTemp, Verbose, TEXT("[LingXuJie] Used slot %d facing %.0f"), Index, CameraYaw);
				if (Index == 0 && SwordAnimAsset)
				{
					// Commit the swing for the clip's length; the state machine keeps it until it ends.
					SwordTimeLeft = SwordLength;
				}
			}
		}
		else if (!bDown)
		{
			bSkillKeysHeld[Index] = false;
		}
	}
}

void ALXJCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);

	LandShakeTime = LandShakeDuration;
	bGliding = false;
	GetCharacterMovement()->GravityScale = 1.35f;
}

void ALXJCharacter::UpdateLandShake(float DeltaSeconds)
{
	if (LandShakeTime <= 0.f)
	{
		return;
	}

	LandShakeTime = FMath::Max(0.f, LandShakeTime - DeltaSeconds);
	const float Alpha = LandShakeTime / FMath::Max(LandShakeDuration, KINDA_SMALL_NUMBER);
	const float Offset = FMath::Sin(LandShakeTime * 62.f) * 3.f * Alpha * Alpha;

	FollowCamera->SetRelativeLocation(FVector(0.f, 0.f, -FMath::Abs(Offset)));
	FollowCamera->SetRelativeRotation(FRotator(Offset * 0.35f, 0.f, 0.f));

	if (LandShakeTime <= 0.f)
	{
		FollowCamera->SetRelativeLocation(FVector::ZeroVector);
		FollowCamera->SetRelativeRotation(FRotator::ZeroRotator);
	}
}

void ALXJCharacter::UpdateLook(float DeltaSeconds)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}

	if (PC->PlayerInput)
	{
		float MouseDX = 0.f;
		float MouseDY = 0.f;
		PC->GetInputMouseDelta(MouseDX, MouseDY);
		CameraYaw += MouseDX * MouseSensitivity;
		CameraPitch = FMath::Clamp(CameraPitch - MouseDY * MouseSensitivity, -70.f, 25.f);
	}

	const bool bLookLeft = PC->IsInputKeyDown(EKeys::Q);
	const bool bLookRight = PC->IsInputKeyDown(EKeys::E);
	if (bLookLeft != bLookRight)
	{
		CameraYaw += (bLookRight ? 1.f : -1.f) * CameraYawRate * DeltaSeconds;
	}

	CameraBoom->SetWorldRotation(FRotator(CameraPitch, CameraYaw, 0.f));
	if (Combat)
	{
		// Attacks follow the camera, not the (possibly stale) actor facing.
		Combat->SetAimDirection(FRotator(0.f, CameraYaw, 0.f).Vector());
	}
	const float TargetFOV = bSprinting ? SprintFieldOfView : DefaultFieldOfView;
	FollowCamera->SetFieldOfView(FMath::FInterpTo(FollowCamera->FieldOfView, TargetFOV, DeltaSeconds, 6.f));
}

void ALXJCharacter::UpdateMove(float DeltaSeconds)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}

	const float ForwardAxis = (PC->IsInputKeyDown(EKeys::W) || PC->IsInputKeyDown(EKeys::Up) ? 1.f : 0.f)
		- (PC->IsInputKeyDown(EKeys::S) || PC->IsInputKeyDown(EKeys::Down) ? 1.f : 0.f);
	const float RightAxis = (PC->IsInputKeyDown(EKeys::D) || PC->IsInputKeyDown(EKeys::Right) ? 1.f : 0.f)
		- (PC->IsInputKeyDown(EKeys::A) || PC->IsInputKeyDown(EKeys::Left) ? 1.f : 0.f);

	bSprinting = (PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift))
		&& (ForwardAxis != 0.f || RightAxis != 0.f);

	const bool bDashing = DashTimeLeft > 0.f;
	GetCharacterMovement()->MaxWalkSpeed = bDashing ? DashSpeed : (bSprinting ? SprintSpeed : WalkSpeed);

	if (ForwardAxis == 0.f && RightAxis == 0.f)
	{
		return;
	}

	const FRotator FlatYaw(0.f, CameraYaw, 0.f);
	AddMovementInput(FlatYaw.Vector(), ForwardAxis);
	AddMovementInput(FRotator(0.f, CameraYaw + 90.f, 0.f).Vector(), RightAxis);
}

void ALXJCharacter::UpdateJumpAndGlide(float DeltaSeconds)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}

	const bool bJumpDown = PC->IsInputKeyDown(EKeys::SpaceBar);
	if (bJumpDown && !bJumpKeyHeld)
	{
		Jump();
	}
	bJumpKeyHeld = bJumpDown;

	// Glide (a minimal "flying sword" stand-in): hold jump while falling.
	UCharacterMovementComponent* Move = GetCharacterMovement();
	const bool bFalling = Move->IsFalling();
	const bool bShouldGlide = bFalling && bJumpDown && Move->Velocity.Z < -50.f;

	if (bShouldGlide && !bGliding)
	{
		bGliding = true;
		Move->GravityScale = GlideGravityScale;
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] Glide start"));
	}
	else if (!bShouldGlide && bGliding)
	{
		bGliding = false;
		Move->GravityScale = 1.35f;
	}

	if (bGliding)
	{
		// Cap the fall and push forward: reads as a slow sword glide rather than a drop.
		if (Move->Velocity.Z < -GlideFallSpeedCap)
		{
			Move->Velocity.Z = -GlideFallSpeedCap;
		}
		AddMovementInput(GetActorForwardVector(), GlideForwardPush * DeltaSeconds / FMath::Max(WalkSpeed, 1.f));
	}
}

void ALXJCharacter::UpdateDash(float DeltaSeconds)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}

	DashCooldownLeft = FMath::Max(0.f, DashCooldownLeft - DeltaSeconds);
	DashTimeLeft = FMath::Max(0.f, DashTimeLeft - DeltaSeconds);

	const bool bDashDown = PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::C);
	if (bDashDown && !bDashKeyHeld && DashCooldownLeft <= 0.f)
	{
		const FRotator FlatYaw(0.f, CameraYaw, 0.f);
		const FVector Direction = bGliding ? GetActorForwardVector() : FlatYaw.Vector();
		LaunchCharacter(Direction * DashSpeed, true, false);
		DashTimeLeft = DashDuration;
		DashCooldownLeft = DashCooldown;
		bDashKeyHeld = true;
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] Dash"));
		return;
	}

	if (!bDashDown)
	{
		bDashKeyHeld = false;
	}
}

void ALXJCharacter::ReadDebugShortcuts()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}

	// Escape quits while there is no menu yet (P0 sandbox convenience).
	if (PC->IsInputKeyDown(EKeys::Escape))
	{
		PC->ConsoleCommand(TEXT("quit"));
	}
}
