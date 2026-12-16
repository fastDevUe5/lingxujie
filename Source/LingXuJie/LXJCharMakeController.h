// The creation scene's input: Enhanced Input only, no per-frame key polling.
//
// Official mechanism: UInputAction + UInputMappingContext + UEnhancedInputComponent::BindAction
// (EnhancedInput/Public/EnhancedInputComponent.h). The mapping context and actions are assets built by
// Tools/build_charmake_input.py; this class only binds handlers and drives the widget/pawn.
//
// The plan (CREATION-PLAN P2): Move(2D) selects row/option, Confirm commits, Cancel resets, Rotate is a
// right-mouse-drag chord, Zoom is the wheel. Each one logs a [LingXuJie] INPUT line so a PIE run can be
// checked by reading the log.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "LXJCharMakeController.generated.h"

class ALXJCharMakePawn;
class UInputAction;
class UInputMappingContext;
class ULXJCreationWidget;
struct FInputActionValue;

UCLASS()
class LINGXUJIE_API ALXJCharMakeController : public APlayerController
{
	GENERATED_BODY()

public:
	ALXJCharMakeController();

	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;

	/** The GameMode hands the spawned panel over once it exists (StartPlay runs after this controller). */
	void SetPanelWidget(ULXJCreationWidget* InWidget);

	/** The panel this scene is driving; public so the PIE panel check can read the live widget. */
	ULXJCreationWidget* GetPanel();

private:
	void OnMove(const FInputActionValue& Value);
	void OnConfirm(const FInputActionValue& Value);
	void OnCancel(const FInputActionValue& Value);
	void OnRotate(const FInputActionValue& Value);
	void OnZoom(const FInputActionValue& Value);

	ALXJCharMakePawn* GetCreationPawn() const;

	UPROPERTY(Transient)
	TObjectPtr<ULXJCreationWidget> PanelWidget;

	/** Kept as a UPROPERTY so the loaded context is not garbage collected between scene loads. */
	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> MappingContext;

	/** Rotate fires every frame while dragging; log a line at most this often (seconds). */
	float LastRotateLogTime = -100.f;
};
