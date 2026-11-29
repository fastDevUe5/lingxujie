// LingXuJie player character: third-person over-shoulder camera, sprint, air glide and a dash.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "LXJCharacter.generated.h"

class UCameraComponent;
class USpringArmComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
class ULXJCombatComponent;
class ULXJHealthComponent;
class ULXJProgressComponent;
class ULXJInventoryComponent;

UCLASS()
class LINGXUJIE_API ALXJCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ALXJCharacter();

	virtual void Tick(float DeltaSeconds) override;

	/** True while Shift is held and the character is moving (exposed for HUD/UI later). */
	UFUNCTION(BlueprintPure, Category = "LingXuJie")
	bool IsSprinting() const { return bSprinting; }

	/** True during the dash window (used later for i-frames). */
	UFUNCTION(BlueprintPure, Category = "LingXuJie")
	bool IsDashing() const { return DashTimeLeft > 0.f; }

	/** True while gliding (holding jump in the air). */
	UFUNCTION(BlueprintPure, Category = "LingXuJie")
	bool IsGliding() const { return bGliding; }

	/** Name of the clip the character is showing, for logs and tests. */
	UFUNCTION(BlueprintPure, Category = "LingXuJie")
	FString GetAnimStateName() const;

	/**
	 * Apply what the creation screen produced: height and build scale the mesh around its current size,
	 * the same 0.9..1.1 range the client uses. Called by the world's GameMode from the flow subsystem.
	 * Hair/face/weapon are logged for now - the mesh is still the merged one until the part library is
	 * wired in (NEXT-SESSION 334 section 4).
	 */
	void ApplyCreationDef(const struct FLXJCharacterDef& Definition);


	ULXJCombatComponent* GetCombatComponent() const { return Combat; }

	ULXJHealthComponent* GetHealthComponent() const { return Health; }

	ULXJProgressComponent* GetProgressComponent() const { return Progress; }

	ULXJInventoryComponent* GetInventoryComponent() const { return Inventory; }

protected:
	virtual void BeginPlay() override;
	virtual void Landed(const FHitResult& Hit) override;

private:
	void UpdateLook(float DeltaSeconds);
	void UpdateMove(float DeltaSeconds);
	void UpdateJumpAndGlide(float DeltaSeconds);
	void UpdateDash(float DeltaSeconds);
	void UpdateLandShake(float DeltaSeconds);
	void ReadDebugShortcuts();
	void UpdateCombatInput();
	void UpdateAnimation(float DeltaSeconds);
	void RunAutoDrive(float DeltaSeconds);

	void HandleDeath(AActor* DeadActor, AActor* Killer);

	UPROPERTY(VisibleAnywhere, Category = "LingXuJie")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, Category = "LingXuJie")
	TObjectPtr<UCameraComponent> FollowCamera;

	// The player's body is ACharacter::Mesh (GetMesh()), configured in the constructor: the five
	// .mod parts of the client's man.chx plus the default garment and shoes, merged into one skinned
	// mesh by Tools/build_character.py. An extra component is not needed - and was wrong for one
	// build, which left the character with two skeletal components and an empty one in front.

	UPROPERTY(VisibleAnywhere, Category = "LingXuJie")
	TObjectPtr<ULXJCombatComponent> Combat;

	UPROPERTY(VisibleAnywhere, Category = "LingXuJie")
	TObjectPtr<ULXJHealthComponent> Health;

	UPROPERTY(VisibleAnywhere, Category = "LingXuJie")
	TObjectPtr<ULXJProgressComponent> Progress;

	UPROPERTY(VisibleAnywhere, Category = "LingXuJie")
	TObjectPtr<ULXJInventoryComponent> Inventory;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Movement")
	float WalkSpeed = 520.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Movement")
	float SprintSpeed = 880.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Movement")
	float DashSpeed = 1850.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Movement")
	float DashDuration = 0.18f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Movement")
	float DashCooldown = 0.75f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Glide")
	float GlideGravityScale = 0.22f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Glide")
	float GlideFallSpeedCap = 240.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Glide")
	float GlideForwardPush = 520.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Camera")
	float CameraYawRate = 110.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Camera")
	float CameraPitchRate = 75.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Camera")
	float MouseSensitivity = 0.6f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Camera")
	float DefaultFieldOfView = 90.f;

	UPROPERTY(EditAnywhere, Category = "LingXuJie|Camera")
	float SprintFieldOfView = 100.f;

	float CameraYaw = 0.f;
	float CameraPitch = -14.f;
	float LandShakeTime = 0.f;
	float LandShakeDuration = 0.2f;
	float DashTimeLeft = 0.f;
	float DashCooldownLeft = 0.f;
	bool bSprinting = false;
	bool bGliding = false;
	bool bJumpKeyHeld = false;
	bool bDashKeyHeld = false;
	bool bGravityWasGlide = false;
	bool bSkillKeysHeld[3] = { false, false, false };
	/** The four clips exported from the client's .anm data; all on one skeleton. */
	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> StandAnimAsset;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> WalkAnimAsset;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> RunAnimAsset;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> SwordAnimAsset;

	/** Which clip is currently playing, so the component is only touched when it changes. */
	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> CurrentAnimAsset;

	/** Seconds left in the committed sword swing. */
	float SwordTimeLeft = 0.f;
	bool bFeetAdjusted = false;

	/** PIE-only self-drive: elapsed time and whether the swing has been fired (see LingXuJie.AutoDrive). */
	float AutoDriveElapsed = 0.f;
	bool bAutoDriveSwung = false;


	/** Length of the sword clip, measured from the asset at BeginPlay. */
	float SwordLength = 1.0f;

	FVector SpawnLocation = FVector::ZeroVector;
};/** What the character should look like it is doing, derived only from numbers so it can be unit tested. */
enum class ELXJAnimState : uint8
{
	Stand,
	Walk,
	Run,
	Sword
};

/**
 * Speed-driven clip choice. Pure on purpose: the tests feed it numbers, so "running plays the run clip"
 * is verified by a machine rather than by watching the viewport.
 *
 * @param Speed       horizontal speed in cm/s
 * @param bSprinting  true while the sprint key is held and the character is moving
 * @param SwordLeft   seconds left in a sword swing (always wins, swings are committed)
 * @param WalkSpeed   the character's walk speed, used as the walking threshold reference
 */
inline ELXJAnimState LXJChooseAnimState(float Speed, bool bSprinting, float SwordLeft, float WalkSpeed)
{
	if (SwordLeft > 0.f)
	{
		return ELXJAnimState::Sword;
	}
	if (Speed <= 30.f)
	{
		return ELXJAnimState::Stand;
	}
	// Sprinting, or simply moving faster than a walk, both read as running.
	return (bSprinting || Speed > WalkSpeed * 1.15f) ? ELXJAnimState::Run : ELXJAnimState::Walk;
}


