#include "LXJCharMakeController.h"

#include "Components/WidgetComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "LXJCharMakePawn.h"
#include "LXJCreationWidget.h"
#include "LXJFrontEndModes.h"
#include "LXJFlowSubsystem.h"
#include "GameFramework/PlayerController.h"
namespace
{
	const TCHAR* IA_MOVE = TEXT("/Game/Input/IA_Move.IA_Move");
	const TCHAR* IA_CONFIRM = TEXT("/Game/Input/IA_Confirm.IA_Confirm");
	const TCHAR* IA_CANCEL = TEXT("/Game/Input/IA_Cancel.IA_Cancel");
	const TCHAR* IA_ROTATE = TEXT("/Game/Input/IA_Rotate.IA_Rotate");
	const TCHAR* IA_ZOOM = TEXT("/Game/Input/IA_Zoom.IA_Zoom");
	const TCHAR* IMC_CHARMAKE = TEXT("/Game/Input/IMC_CharMake.IMC_CharMake");
}

ALXJCharMakeController::ALXJCharMakeController()
{
	PrimaryActorTick.bCanEverTick = false;
}

void ALXJCharMakeController::BeginPlay()
{
	Super::BeginPlay();

	// The mapping context is what makes the six actions fire; it goes on the local player's Enhanced Input
	// subsystem, which is the official place for per-player input state (EnhancedInputSubsystems.h).
	if (ULocalPlayer* LocalPlayer = GetLocalPlayer())
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
				ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(LocalPlayer))
		{
			MappingContext = LoadObject<UInputMappingContext>(nullptr, IMC_CHARMAKE);
			if (MappingContext)
			{
				Subsystem->AddMappingContext(MappingContext, 0);
				UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: mapping context %s added (%d mapping(s))"),
					*MappingContext->GetName(), MappingContext->GetMappings().Num());
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] INPUT: missing %s"), IMC_CHARMAKE);
			}
		}
	}

	// The creation panel is a real UMG panel with buttons, sliders and a text box: the mouse must reach it.
	// FInputModeGameAndUI keeps the game (Enhanced Input: Move/Confirm/Cancel/Rotate/Zoom) receiving input
	// while the cursor can click the panel; the cursor is shown and not hidden when a control captures it.
	FInputModeGameAndUI InputMode;
	InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	InputMode.SetHideCursorDuringCapture(false);
	SetInputMode(InputMode);
	SetShowMouseCursor(true);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: GameAndUI input mode, mouse cursor shown"));
}

void ALXJCharMakeController::SetupInputComponent()
{
	Super::SetupInputComponent();

	UEnhancedInputComponent* Enhanced = Cast<UEnhancedInputComponent>(InputComponent);
	if (!Enhanced)
	{
		UE_LOG(LogTemp, Warning,
			TEXT("[LingXuJie] INPUT: input component is not UEnhancedInputComponent (check DefaultInput.ini)"));
		return;
	}

	// Explicit BindAction calls with the literal method pointer: clear, and the binding is easy to diagnose.
	auto Load = [](const TCHAR* Path) -> UInputAction*
	{
		return LoadObject<UInputAction>(nullptr, Path);
	};

	int32 Bound = 0;
	if (UInputAction* Action = Load(IA_MOVE))
	{
		Enhanced->BindAction(Action, ETriggerEvent::Started, this, &ALXJCharMakeController::OnMove);
		++Bound;
	}
	if (UInputAction* Action = Load(IA_CONFIRM))
	{
		Enhanced->BindAction(Action, ETriggerEvent::Started, this, &ALXJCharMakeController::OnConfirm);
		++Bound;
	}
	if (UInputAction* Action = Load(IA_CANCEL))
	{
		Enhanced->BindAction(Action, ETriggerEvent::Started, this, &ALXJCharMakeController::OnCancel);
		++Bound;
	}
	if (UInputAction* Action = Load(IA_ROTATE))
	{
		Enhanced->BindAction(Action, ETriggerEvent::Triggered, this, &ALXJCharMakeController::OnRotate);
		++Bound;
	}
	if (UInputAction* Action = Load(IA_ZOOM))
	{
		Enhanced->BindAction(Action, ETriggerEvent::Triggered, this, &ALXJCharMakeController::OnZoom);
		++Bound;
	}

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: %d action binding(s) set up"), Bound);
}

void ALXJCharMakeController::SetPanelWidget(ULXJCreationWidget* InWidget)
{
	PanelWidget = InWidget;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: controller bound to %s"),
		InWidget ? *InWidget->GetName() : TEXT("no widget"));
}

ULXJCreationWidget* ALXJCharMakeController::GetPanel()
{
	if (!PanelWidget)
	{
		// In case the GameMode spawned the panel before this controller could be handed the pointer.
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (UWidgetComponent* Component = It->FindComponentByClass<UWidgetComponent>())
			{
				if (ULXJCreationWidget* Widget = Cast<ULXJCreationWidget>(Component->GetWidget()))
				{
					PanelWidget = Widget;
					break;
				}
			}
		}
	}
	return PanelWidget;
}

ALXJCharMakePawn* ALXJCharMakeController::GetCreationPawn() const
{
	return Cast<ALXJCharMakePawn>(GetPawn());
}

void ALXJCharMakeController::OnMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();

	if (ULXJCreationWidget* Panel = GetPanel())
	{
		if (FMath::Abs(Axis.Y) >= 0.5f)
		{
			Panel->StepRow(Axis.Y > 0.f ? -1 : 1);
		}
		if (FMath::Abs(Axis.X) >= 0.5f)
		{
			Panel->StepChoice(Axis.X > 0.f ? 1 : -1);
		}
		// The widget pushes its state to the preview GameMode itself (ApplyToPreview), so keyboard and mouse
		// both go through one notification path (LXJ-488).
	}
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: move axis (%.1f, %.1f)"), Axis.X, Axis.Y);
}

void ALXJCharMakeController::OnConfirm(const FInputActionValue& Value)
{
	if (ULXJCreationWidget* Panel = GetPanel())
	{
		// The create button calls the same TryCommit (name validation + flow commit) - one state, one path.
		Panel->TryCommit();
	}
}

void ALXJCharMakeController::OnCancel(const FInputActionValue& Value)
{
	if (ULXJCreationWidget* Panel = GetPanel())
	{
		Panel->ResetSelection();
	}
}

void ALXJCharMakeController::OnRotate(const FInputActionValue& Value)
{
	const FVector2D Delta = Value.Get<FVector2D>();
	ALXJCharMakePawn* Avatar = GetCreationPawn();
	if (!Avatar)
	{
		return;
	}

	Avatar->AddOrbitInput(Delta);

	const float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	if (Now - LastRotateLogTime >= 0.5f)
	{
		LastRotateLogTime = Now;
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: rotate drag (%.1f, %.1f) -> character yaw %.0f"),
			Delta.X, Delta.Y, Avatar->GetCharacterYaw());
	}
}

void ALXJCharMakeController::OnZoom(const FInputActionValue& Value)
{
	if (ALXJCharMakePawn* Avatar = GetCreationPawn())
	{
		Avatar->AddZoom(Value.Get<float>());
	}
}
