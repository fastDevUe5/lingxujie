#include "LXJLoginHUD.h"

#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "GameFramework/PlayerController.h"
#include "LXJFlowSubsystem.h"
#include "UObject/StrongObjectPtr.h"

namespace
{
	// Named, not anonymous-scope-shared with the other HUDs: UBT's unity build puts several .cpp files in one
	// translation unit, so identical helper names collide (error C2084, measured 2026-11-29).
	const FLinearColor LoginPanelBack(0.03f, 0.04f, 0.06f, 0.86f);
	const FLinearColor LoginGold(0.96f, 0.82f, 0.46f, 1.f);
	const FLinearColor LoginInk(0.90f, 0.92f, 0.96f, 1.f);
	const FLinearColor LoginDim(0.55f, 0.60f, 0.70f, 1.f);

	TStrongObjectPtr<UFont> GLoginFont;

	UFont* LoginFont()
	{
		if (!GLoginFont.IsValid())
		{
			GLoginFont.Reset(LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto")));
		}
		return GLoginFont.Get();
	}
}

void ALXJLoginHUD::BeginPlay()
{
	Super::BeginPlay();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: HUD up (create-character entry points at the creation scene)"));
}

void ALXJLoginHUD::PollInput()
{
	APlayerController* PC = GetOwningPlayerController();
	if (!PC || bStarting)
	{
		return;
	}
	const bool bDown = PC->IsInputKeyDown(EKeys::Enter);
	if (bDown && !bEnterHeld)
	{
		// The client's login screen opens character creation from a button; here it is the button below.
		bStarting = true;
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: enter -> character creation"));
		if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(PC))
		{
			Flow->StartCharMake();
		}
	}
	bEnterHeld = bDown;
}

void ALXJLoginHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas)
	{
		return;
	}
	PollInput();

	UFont* Font = LoginFont();
	if (!Font)
	{
		return;
	}
	const float Width = Canvas->ClipX;
	const float Height = Canvas->ClipY;
	const float Scale = FMath::Min(Width / 1024.f, Height / 768.f);

	auto Text = [this, Font](const FString& Value, float X, float Y, const FLinearColor& Color, float TextScale)
	{
		FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(Value), Font, Color);
		Item.Scale = FVector2D(TextScale, TextScale);
		Canvas->DrawItem(Item);
	};

	// Title, top-centre, like the client's front screen.
	{
		FCanvasTextItem Title(FVector2D(Width * 0.5f, Height * 0.12f), FText::FromString(TEXT("新 墨 香")), Font,
			LoginGold);
		Title.Scale = FVector2D(Scale * 2.4f, Scale * 2.4f);
		Title.bCentreX = true;
		Canvas->DrawItem(Title);
	}

	// Buttons column, centred.
	const float PanelW = 320.f * Scale;
	const float PanelX = Width * 0.5f - PanelW * 0.5f;
	const float PanelY = Height * 0.34f;
	const float ButtonH = 40.f * Scale;

	FCanvasTileItem MenuPanel(FVector2D(PanelX, PanelY), FVector2D(PanelW, ButtonH * 2.6f), LoginPanelBack);
	MenuPanel.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(MenuPanel);

	auto Button = [this, Font, Scale, Width](const FString& Label, float X, float Y, float W, float H,
	                                         bool bPrimary)
	{
		FCanvasTileItem ButtonBack(FVector2D(X, Y), FVector2D(W, H),
			bPrimary ? FLinearColor(0.18f, 0.15f, 0.08f, 0.95f) : FLinearColor(0.10f, 0.12f, 0.16f, 0.95f));
		ButtonBack.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(ButtonBack);

		FCanvasTextItem Item(FVector2D(X + W * 0.5f, Y + H * 0.28f), FText::FromString(Label), Font, LoginInk);
		Item.Scale = FVector2D(Scale, Scale);
		Item.bCentreX = true;
		Canvas->DrawItem(Item);
	};

	Button(TEXT("创建角色"), PanelX + 10.f * Scale, PanelY + 10.f * Scale, PanelW - 20.f * Scale, ButtonH, true);
	Button(TEXT("进入已有角色（未实现）"), PanelX + 10.f * Scale, PanelY + 10.f * Scale + ButtonH * 1.3f,
		PanelW - 20.f * Scale, ButtonH, false);

	Text(TEXT("Enter = 创建角色"), Width * 0.5f - 56.f * Scale, PanelY + ButtonH * 2.6f + 10.f * Scale, LoginDim,
		Scale * 0.9f);
}
