#include "LXJCharMakeHUD.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "GameFramework/PlayerController.h"
#include "LXJCharMakeOptionsData.h"
#include "LXJCreation.h"
#include "LXJFlowSubsystem.h"
#include "UObject/StrongObjectPtr.h"

namespace
{
	// Same palette as the placeholder screen: ink ground, thin gold rules, jade accents.
	const FLinearColor PanelBack(0.03f, 0.04f, 0.06f, 0.86f);
	const FLinearColor FrameGold(0.78f, 0.64f, 0.34f, 0.9f);
	const FLinearColor RowGold(0.96f, 0.82f, 0.46f, 1.f);
	const FLinearColor RowInk(0.90f, 0.92f, 0.96f, 1.f);
	const FLinearColor RowDim(0.55f, 0.60f, 0.70f, 1.f);
	const FLinearColor RowSelect(0.17f, 0.14f, 0.07f, 0.92f);
	const FLinearColor SliderFill(0.42f, 0.86f, 0.72f, 1.f);

	enum ERow
	{
		RowSex = 0,
		RowHair,
		RowFace,
		RowWeapon,
		RowHeight,
		RowBuild,
		RowCount
	};

	TStrongObjectPtr<UFont> GFont;

	UFont* CharMakeFont()
	{
		if (!GFont.IsValid())
		{
			// A runtime composite font: its DroidSansFallback sub-face is why the Chinese labels render.
			GFont.Reset(LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto")));
		}
		return GFont.Get();
	}

	const LXJCharMakeOptions::FGroup& GetOptionGroup(int32 Index)
	{
		static const LXJCharMakeOptions::FGroup Empty{ nullptr, nullptr, 0, nullptr };
		return (Index >= 0 && Index < LXJCharMakeOptions::GroupCount) ? LXJCharMakeOptions::Groups[Index]
		                                                             : Empty;
	}
}

ALXJCharMakeHUD::ALXJCharMakeHUD()
{
	NameText = TEXT("少侠");
}

void ALXJCharMakeHUD::BeginPlay()
{
	Super::BeginPlay();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: HUD up, %d option group(s) from the client table"),
		LXJCharMakeOptions::GroupCount);
}

FLXJCharacterDef ALXJCharMakeHUD::GetDefinition() const
{
	FLXJCharacterDef Definition;
	Definition.Name = NameText;
	Definition.Sex = Sex;
	Definition.Hair = Hair;
	Definition.Face = Face;
	Definition.Weapon = Weapon;
	Definition.Height = Height;
	Definition.Build = Build;
	return Definition;
}

void ALXJCharMakeHUD::ChangeValue(int32 Delta)
{
	switch (SelectedRow)
	{
	case RowSex:    Sex = static_cast<uint8>(LXJCreation::StepIndex(Sex, Delta, GetOptionGroup(0).Count)); break;
	case RowHair:   Hair = static_cast<uint8>(LXJCreation::StepIndex(Hair, Delta, GetOptionGroup(1).Count)); break;
	case RowFace:   Face = static_cast<uint8>(LXJCreation::StepIndex(Face, Delta, GetOptionGroup(2).Count)); break;
	case RowWeapon: Weapon = static_cast<uint8>(LXJCreation::StepIndex(Weapon, Delta, GetOptionGroup(3).Count)); break;
	case RowHeight: Height = FMath::Clamp(Height + Delta * 0.05f, 0.f, 1.f); break;
	case RowBuild:  Build = FMath::Clamp(Build + Delta * 0.05f, 0.f, 1.f); break;
	default: break;
	}

	const FLXJCharacterDef Definition = GetDefinition();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: row %d -> %s"), SelectedRow, *Definition.ToLogString());
}

void ALXJCharMakeHUD::Commit()
{
	if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayerController()))
	{
		Flow->CommitCharacter(GetDefinition());
	}
}

void ALXJCharMakeHUD::ResetToDefaults()
{
	Sex = 0;
	Hair = 0;
	Face = 0;
	Weapon = 0;
	Height = 0.5f;
	Build = 0.5f;
	SelectedRow = 0;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: reset to the client's defaults (%s)"),
		*GetDefinition().ToLogString());
}

void ALXJCharMakeHUD::PollInput()
{
	APlayerController* PC = GetOwningPlayerController();
	if (!PC)
	{
		return;
	}

	// Up, Down, Left, Right, Enter, Escape: the same edge-detected poll the rest of the project uses.
	const FKey Keys[6] = { EKeys::Up, EKeys::Down, EKeys::Left, EKeys::Right, EKeys::Enter, EKeys::Escape };
	bool Pressed[6] = {};
	for (int32 Index = 0; Index < 6; ++Index)
	{
		const bool bDown = PC->IsInputKeyDown(Keys[Index]);
		Pressed[Index] = bDown && !bKeyHeld[Index];
		bKeyHeld[Index] = bDown;
	}

	if (Pressed[0])
	{
		SelectedRow = (SelectedRow + RowCount - 1) % RowCount;
	}
	if (Pressed[1])
	{
		SelectedRow = (SelectedRow + 1) % RowCount;
	}
	if (Pressed[2])
	{
		ChangeValue(-1);
	}
	if (Pressed[3])
	{
		ChangeValue(+1);
	}
	if (Pressed[4])
	{
		Commit();
	}
	if (Pressed[5])
	{
		ResetToDefaults();
	}
}

void ALXJCharMakeHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas)
	{
		return;
	}

	PollInput();

	const float Width = Canvas->ClipX;
	const float HeightPx = Canvas->ClipY;
	Scale = FMath::Min(Width / 1024.f, HeightPx / 768.f);

	// The client anchors the panel to the right edge; the owner's screenshot puts it a little below the
	// top, so it is placed there rather than at the script's bottom-right offset (recorded in
	// Docs/CREATION-UI-ORIGINAL.md).
	PanelW = 251.f * Scale;
	PanelH = 389.f * Scale;
	PanelX = Width - PanelW - 12.f * Scale;
	PanelY = HeightPx * 0.13f;

	DrawPanel();
}

void ALXJCharMakeHUD::DrawPanel()
{
	UFont* Font = CharMakeFont();
	if (!Font || !Canvas)
	{
		return;
	}

	// Panel body + a thin gold frame, like a carved plaque.
	FCanvasTileItem Back(FVector2D(PanelX, PanelY), FVector2D(PanelW, PanelH), PanelBack);
	Back.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Back);

	FCanvasTileItem Top(FVector2D(PanelX, PanelY), FVector2D(PanelW, 1.f), FrameGold);
	Top.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Top);

	auto Text = [this, Font](const FString& Value, float X, float Y, const FLinearColor& Color, float TextScale)
	{
		if (Value.IsEmpty())
		{
			return;
		}
		FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(Value), Font, Color);
		Item.Scale = FVector2D(TextScale, TextScale);
		Canvas->DrawItem(Item);
	};

	// Title: 创建角色, centred in the panel's caption strip.
	{
		FCanvasTextItem Title(FVector2D(PanelX + PanelW * 0.5f, PanelY + 4.f * Scale),
			FText::FromString(TEXT("创建角色")), Font, RowGold);
		Title.Scale = FVector2D(Scale, Scale);
		Title.bCentreX = true;
		Canvas->DrawItem(Title);
	}

	// Row label + value pairs, at the client's design-space offsets inside the panel.
	struct FRowSpec
	{
		const TCHAR* Label;
		float LabelY;
		float ValueY;
		float ArrowY;
	};

	const FRowSpec Rows[RowCount] = {
		{ TEXT("性别"), 110.f, 110.f, 108.f },
		{ TEXT("发型"), 140.f, 140.f, 138.f },
		{ TEXT("脸型"), 170.f, 170.f, 167.f },
		{ TEXT("武器"), 220.f, 220.f, 217.f },
		{ TEXT("身高"), 275.f, 275.f, 275.f },
		{ TEXT("体型"), 305.f, 305.f, 305.f },
	};

	for (int32 Row = 0; Row < RowCount; ++Row)
	{
		const bool bSelected = (Row == SelectedRow);
		const float LabelY = PanelY + Rows[Row].LabelY * Scale;
		const float ValueY = PanelY + Rows[Row].ValueY * Scale;

		if (bSelected)
		{
			FCanvasTileItem Highlight(FVector2D(PanelX + 6.f * Scale, ValueY - 4.f * Scale),
				FVector2D(PanelW - 12.f * Scale, 22.f * Scale), RowSelect);
			Highlight.BlendMode = SE_BLEND_Translucent;
			Canvas->DrawItem(Highlight);
		}

		Text(Rows[Row].Label, PanelX + 21.f * Scale, LabelY,
			bSelected ? RowGold : RowDim, Scale);

		if (Row == RowHeight || Row == RowBuild)
		{
			const float Value = (Row == RowHeight) ? Height : Build;
			DrawSlider(PanelX + 95.f * Scale, ValueY, 157.f * Scale, 12.f * Scale, Value, bSelected, Scale);
			continue;
		}

		const LXJCharMakeOptions::FGroup& Current = GetOptionGroup(Row);
		const int32 Index = (Row == RowSex) ? Sex : (Row == RowHair) ? Hair : (Row == RowFace) ? Face : Weapon;
		const FString Value = (Current.Options && Current.Count > 0)
			? FString(Current.Options[FMath::Clamp(Index, 0, Current.Count - 1)].Label)
			: FString(TEXT("--"));

		DrawRowValue(Value, PanelX + 91.f * Scale, ValueY, 100.f * Scale, bSelected, Scale);
		DrawArrow(PanelX + 60.f * Scale, PanelY + Rows[Row].ArrowY * Scale, Scale, -1.f, bSelected);
		DrawArrow(PanelX + 200.f * Scale, PanelY + Rows[Row].ArrowY * Scale, Scale, +1.f, bSelected);
	}

	// Name row: the client has an edit box plus a 检测 button; this skeleton shows the default name and
	// leaves real text entry to the next block (recorded in the header comment).
	Text(TEXT("名称"), PanelX + 21.f * Scale, PanelY + 56.f * Scale, RowDim, Scale);
	DrawRowValue(NameText, PanelX + 60.f * Scale, PanelY + 50.f * Scale, 120.f * Scale, false, Scale);
	DrawButton(TEXT("检测"), PanelX + 185.f * Scale, PanelY + 52.f * Scale, 56.f * Scale, 19.f * Scale,
		false, Scale);

	DrawButton(TEXT("创建"), PanelX + 53.f * Scale, PanelY + 350.f * Scale, 56.f * Scale, 19.f * Scale,
		SelectedRow >= 0, Scale);
	DrawButton(TEXT("取消"), PanelX + 143.f * Scale, PanelY + 350.f * Scale, 56.f * Scale, 19.f * Scale,
		false, Scale);

	Text(TEXT("↑↓ 选行   ←→ 换项   Enter 创建   Esc 恢复默认"), PanelX, PanelY + PanelH + 6.f * Scale,
		RowDim, Scale * 0.9f);
}

void ALXJCharMakeHUD::DrawRowLabel(const FString& Text, float X, float Y, float TextScale)
{
	DrawRowValue(Text, X, Y, 0.f, false, TextScale);
}

void ALXJCharMakeHUD::DrawRowValue(const FString& Text, float X, float Y, float Width, bool bSelected,
                                   float TextScale)
{
	UFont* Font = CharMakeFont();
	if (!Font || !Canvas || Text.IsEmpty())
	{
		return;
	}
	FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(Text), Font,
		bSelected ? RowInk : RowDim);
	Item.Scale = FVector2D(TextScale, TextScale);
	if (Width > 0.f)
	{
		Item.bCentreX = true;
		Item.Position.X = X + Width * 0.5f;
	}
	Canvas->DrawItem(Item);
}

void ALXJCharMakeHUD::DrawArrow(float X, float Y, float TextScale, float Direction, bool bSelected)
{
	UFont* Font = CharMakeFont();
	if (!Font || !Canvas)
	{
		return;
	}
	const TCHAR* Glyph = (Direction < 0.f) ? TEXT("<") : TEXT(">");
	FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(Glyph), Font, bSelected ? RowGold : RowDim);
	Item.Scale = FVector2D(TextScale, TextScale);
	Canvas->DrawItem(Item);
}

void ALXJCharMakeHUD::DrawSlider(float X, float Y, float Width, float BarHeight, float Value,
                                 bool bSelected, float TextScale)
{
	if (!Canvas)
	{
		return;
	}
	FCanvasTileItem Track(FVector2D(X, Y), FVector2D(Width, BarHeight), FLinearColor(0.12f, 0.14f, 0.18f, 0.9f));
	Track.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Track);

	FCanvasTileItem Fill(FVector2D(X, Y), FVector2D(Width * FMath::Clamp(Value, 0.f, 1.f), BarHeight),
		bSelected ? SliderFill : FLinearColor(0.35f, 0.55f, 0.48f, 1.f));
	Fill.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Fill);

	// The client's handle is a small cap on the bar; a 6 px block reads the same at any size.
	const float HandleX = X + Width * FMath::Clamp(Value, 0.f, 1.f) - 3.f * TextScale;
	FCanvasTileItem Handle(FVector2D(HandleX, Y - 2.f * TextScale),
		FVector2D(6.f * TextScale, BarHeight + 4.f * TextScale), FrameGold);
	Handle.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Handle);
}

void ALXJCharMakeHUD::DrawButton(const FString& Text, float X, float Y, float Width, float ButtonHeight,
                                 bool bHighlight, float TextScale)
{
	if (!Canvas)
	{
		return;
	}
	FCanvasTileItem Back(FVector2D(X, Y), FVector2D(Width, ButtonHeight),
		bHighlight ? FLinearColor(0.18f, 0.15f, 0.08f, 0.95f) : FLinearColor(0.10f, 0.12f, 0.16f, 0.95f));
	Back.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Back);

	UFont* Font = CharMakeFont();
	if (!Font)
	{
		return;
	}
	FCanvasTextItem Item(FVector2D(X, Y + 3.f * TextScale), FText::FromString(Text), Font, RowInk);
	Item.Scale = FVector2D(TextScale, TextScale);
	Item.bCentreX = true;
	Item.Position.X = X + Width * 0.5f;
	Canvas->DrawItem(Item);
}
