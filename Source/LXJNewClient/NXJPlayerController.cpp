#include "NXJPlayerController.h"
#include "NXJHUDWidget.h"
#include "Blueprint/UserWidget.h"
#include "EnhancedInputSubsystems.h"
#include "InputMappingContext.h"
#include "Engine/LocalPlayer.h"

ANXJPlayerController::ANXJPlayerController()
{
	bShowMouseCursor = false;
}

void ANXJPlayerController::BeginPlay()
{
	Super::BeginPlay();

	FInputModeGameOnly InputMode;
	InputMode.SetConsumeCaptureMouseDown(true);
	SetInputMode(InputMode);
	bShowMouseCursor = false;

	if (ULocalPlayer* LocalPlayer = GetLocalPlayer())
	{
		if (UEnhancedInputLocalPlayerSubsystem* InputSubsystem = LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
		{
			UInputMappingContext* Mapping = LoadObject<UInputMappingContext>(nullptr, TEXT("/Game/NewClient/Input/IMC_NXJ_Default.IMC_NXJ_Default"));
			if (Mapping)
			{
				InputSubsystem->AddMappingContext(Mapping, 0);
				UE_LOG(LogTemp, Display, TEXT("[NewClient] INPUT mapping-context added mappings=%d"), Mapping->GetMappings().Num());
			}
			else
			{
				UE_LOG(LogTemp, Error, TEXT("[NewClient] INPUT mapping-context asset missing"));
			}
		}
	}

	if (IsLocalController())
	{
		UNXJHUDWidget* Widget = CreateWidget<UNXJHUDWidget>(this, UNXJHUDWidget::StaticClass());
		if (Widget)
		{
			Widget->AddToViewport(0);
			UE_LOG(LogTemp, Display, TEXT("[NewClient] HUD created class=%s"), *Widget->GetClass()->GetName());
		}
		else
		{
			UE_LOG(LogTemp, Error, TEXT("[NewClient] HUD creation failed"));
		}
	}
}
