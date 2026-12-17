// The creation scene's own pawn: it does nothing but own a camera that orbits the character being made.
//
// The player character (ALXJCharacter) must NOT be spawned here - it polls global keys every frame for
// movement and combat, so "no gameplay input in this scene" is achieved by not spawning it at all
// (Docs/SCENE-ARCHITECTURE.md section 4, rule 4). The controls mirror the client's CCharMake::Process:
// right-drag vertically turns the camera, right-drag horizontally turns the character, the wheel zooms.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "LXJCharMakePawn.generated.h"

class UCameraComponent;
class USpringArmComponent;

UCLASS()
class LINGXUJIE_API ALXJCharMakePawn : public APawn
{
	GENERATED_BODY()

public:
	ALXJCharMakePawn();

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;

	/** Which way the camera looks around the character, in degrees. */
	UPROPERTY(EditAnywhere, Category = "Creation")
	float OrbitYaw = 90.f;

	UPROPERTY(EditAnywhere, Category = "Creation")
	float OrbitPitch = -6.f;

	/** Distance from the character, in cm. The client zooms between roughly 150 and 900. */
	UPROPERTY(EditAnywhere, Category = "Creation")
	float Distance = 650.f;

	UPROPERTY(EditAnywhere, Category = "Creation")
	float MinDistance = 150.f;

	UPROPERTY(EditAnywhere, Category = "Creation")
	float MaxDistance = 900.f;

	/** Look at the character's chest rather than its feet. */
	UPROPERTY(EditAnywhere, Category = "Creation")
	float TargetHeight = 90.f;

	UPROPERTY(EditAnywhere, Category = "Creation")
	float RotateSpeedYaw = 0.25f;

	UPROPERTY(EditAnywhere, Category = "Creation")
	float RotateSpeedPitch = 0.15f;

	/** The actor the camera orbits and the drag turns; found by this tag if not set. */
	UPROPERTY(EditAnywhere, Category = "Creation")
	TWeakObjectPtr<AActor> PreviewTarget;

	UPROPERTY(EditAnywhere, Category = "Creation")
	FName PreviewTargetTag = TEXT("CreationPreview");

	/** Extra yaw applied to the character by horizontal dragging (client: 0.3 deg per pixel). */
	UFUNCTION(BlueprintPure, Category = "Creation")
	float GetCharacterYaw() const { return CharacterYaw; }

	UFUNCTION(BlueprintPure, Category = "Creation")
	float GetDistance() const { return Distance; }

	/** Driven by ALXJCharMakeController's Enhanced Input bindings (P2): drag deltas and wheel steps. */
	void AddOrbitInput(const FVector2D& Delta);
	void AddZoom(float Amount);
	/** Author the initial facing (LXJ-508: the fixed camera looks +X, so the character starts facing -X). */
	void SetCharacterYaw(float InYaw);

private:
	void ApplyCamera();

	UPROPERTY(VisibleAnywhere, Category = "Creation")
	TObjectPtr<USceneComponent> OrbitRoot;

	UPROPERTY(VisibleAnywhere, Category = "Creation")
	TObjectPtr<USpringArmComponent> Boom;

	UPROPERTY(VisibleAnywhere, Category = "Creation")
	TObjectPtr<UCameraComponent> Camera;

	float CharacterYaw = 0.f;
};
