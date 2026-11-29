#include "LXJHUD.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "LXJCharacter.h"
#include "LXJCreation.h"
#include "UObject/StrongObjectPtr.h"
#include "LXJCombatComponent.h"
#include "LXJHealthComponent.h"
#include "LXJInventoryComponent.h"
#include "LXJItems.h"
#include "LXJProgressComponent.h"
#include "GameFramework/PlayerController.h"

namespace
{
	const FLinearColor Paper(0.92f, 0.95f, 1.0f, 1.f);
	const FLinearColor Dim(0.60f, 0.66f, 0.76f, 1.f);
	const FLinearColor Gold(1.0f, 0.80f, 0.32f, 1.f);
	const FLinearColor Jade(0.35f, 0.90f, 0.72f, 1.f);
	const FLinearColor QiBlue(0.38f, 0.70f, 1.0f, 1.f);
	const FLinearColor HpRed(0.92f, 0.30f, 0.28f, 1.f);
	const FLinearColor ExpViolet(0.72f, 0.52f, 1.0f, 1.f);
	const FLinearColor Back(0.02f, 0.03f, 0.05f, 0.72f);
}

void ALXJHUD::AddDamageNumber(const FVector& WorldLocation, float Amount)
{
	FDamagePopup Popup;
	Popup.World = WorldLocation;
	Popup.Text = FString::Printf(TEXT("%d"), FMath::RoundToInt(Amount));
	DamagePopups.Add(Popup);
}

void ALXJHUD::AddPickupToast(const FString& Text)
{
	FToast Toast;
	Toast.Text = Text;
	Toasts.Add(Toast);

	// Keep the feed short: five lines is plenty for a prototype.
	while (Toasts.Num() > 5)
	{
		Toasts.RemoveAt(0);
	}
}

void ALXJHUD::DrawLootFeed(float DeltaSeconds, float ScreenWidth)
{
	for (int32 Index = Toasts.Num() - 1; Index >= 0; --Index)
	{
		FToast& Toast = Toasts[Index];
		Toast.Age += DeltaSeconds;
		if (Toast.Age >= Toast.Life)
		{
			Toasts.RemoveAt(Index);
			continue;
		}
	}

	// Newest last, scrolling up from the bottom of the feed block.
	float Y = 150.f;
	for (int32 Index = 0; Index < Toasts.Num(); ++Index)
	{
		const FToast& Toast = Toasts[Index];
		const float Alpha = FMath::Clamp(1.f - (Toast.Age / Toast.Life), 0.f, 1.f);
		DrawLabel(Toast.Text, ScreenWidth - 250.f, Y, FLinearColor(0.85f, 0.95f, 1.0f, Alpha), 0.95f);
		Y += 22.f;
	}
}

// ---- character-creation screen (Docs/CREATION-UI.md) -------------------------------------------
// The state lives in a file-static rather than on ALXJHUD: a new member changes the class layout,
// which Live Coding cannot patch (AGENTS 2b), and this is the static-transition stub - one screen,
// one player, nothing to keep apart per instance. It becomes a real component once character
// generation lands and the choice has somewhere to go.
namespace
{
	FLXJCreationModel GCreationModel;
	TStrongObjectPtr<UFont> GCreationFont;
	bool bCreationTriedLoad = false;
	/** Which world the state above belongs to; a new PIE session loads the table again and resets it. */
	UWorld* CreationWorld = nullptr;
	FString CreationNoteText;
	float CreationNoteAge = 99.f;

	enum ECreationKey : int32
	{
		CreationKeyUp,
		CreationKeyDown,
		CreationKeyLeft,
		CreationKeyRight,
		CreationKeyEnter,
		CreationKeyEscape,
		CreationKeyCount
	};
	bool GCreationKeyHeld[CreationKeyCount] = { false, false, false, false, false, false };

	const FLinearColor CreationScrim(0.010f, 0.014f, 0.026f, 0.90f);
	const FLinearColor CreationPanel(0.026f, 0.034f, 0.052f, 0.88f);
	const FLinearColor CreationSelect(0.17f, 0.14f, 0.07f, 0.92f);
	const FLinearColor CreationRule(0.78f, 0.64f, 0.34f, 0.85f);
	const FLinearColor CreationGold(0.96f, 0.82f, 0.46f, 1.f);
	const FLinearColor CreationInk(0.90f, 0.92f, 0.96f, 1.f);
	const FLinearColor CreationDim(0.55f, 0.60f, 0.70f, 1.f);
	const FLinearColor CreationJade(0.42f, 0.86f, 0.72f, 1.f);

	// A runtime composite font: its sub-typeface is DroidSansFallback, so Chinese renders. The legacy
	// SmallFont this HUD uses everywhere else is an offline 256-glyph Latin font - Chinese would be
	// tofu there, which is why this screen loads its own.
	UFont* CreationFont()
	{
		if (!GCreationFont.IsValid())
		{
			UFont* Font = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto"));
			if (!Font && GEngine)
			{
				Font = GEngine->GetSmallFont();
			}
			GCreationFont.Reset(Font);
		}
		return GCreationFont.Get();
	}

	void CreationText(UCanvas* Canvas, const FString& Text, float X, float Y, const FLinearColor& Color, float Scale, bool bCenter)
	{
		UFont* Font = CreationFont();
		if (!Font || !Canvas || Text.IsEmpty())
		{
			return;
		}
		FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(Text), Font, Color);
		Item.Scale = FVector2D(Scale, Scale);
		Item.bCentreX = bCenter;
		Canvas->DrawItem(Item);
	}

	void CreationRect(UCanvas* Canvas, float X, float Y, float Width, float Height, const FLinearColor& Color)
	{
		if (!Canvas || Width <= 0.f || Height <= 0.f)
		{
			return;
		}
		FCanvasTileItem Tile(FVector2D(X, Y), FVector2D(Width, Height), Color);
		Tile.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Tile);
	}

	void CreationSetNote(const FString& Text)
	{
		CreationNoteText = Text;
		CreationNoteAge = 0.f;
	}

	void EnsureCreationData(UWorld* World)
	{
		if (World == CreationWorld && bCreationTriedLoad)
		{
			return;
		}
		// A new PIE session or level starts from what man.chx declares: the state is process-wide (see
		// above), so without this the next session would open on the last session's pick.
		CreationWorld = World;
		bCreationTriedLoad = true;
		for (int32 Index = 0; Index < CreationKeyCount; ++Index)
		{
			GCreationKeyHeld[Index] = false;
		}
		if (GCreationModel.Load())
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CREATE: %d categories / %d options loaded (%s)"),
				GCreationModel.Table.Categories.Num(), GCreationModel.Table.OptionCount(),
				*GCreationModel.DescribeSelection());
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] CREATE: data unusable: %s"), *GCreationModel.LoadError);
		}
	}

	void ResetCreationKeys()
	{
		for (int32 Index = 0; Index < CreationKeyCount; ++Index)
		{
			GCreationKeyHeld[Index] = false;
		}
	}

	void UpdateCreationInput(APlayerController* PC, float DeltaSeconds)
	{
		CreationNoteAge += DeltaSeconds;
		if (!PC)
		{
			return;
		}

		// Edge detection, same hand as UpdateCombatInput: the client polls keys every frame, so a held
		// arrow would otherwise walk the list to its end in a few milliseconds.
		const FKey Keys[CreationKeyCount] = {
			EKeys::Up, EKeys::Down, EKeys::Left, EKeys::Right, EKeys::Enter, EKeys::Escape
		};
		bool Pressed[CreationKeyCount] = {};
		for (int32 Index = 0; Index < CreationKeyCount; ++Index)
		{
			const bool bDown = PC->IsInputKeyDown(Keys[Index]);
			Pressed[Index] = bDown && !GCreationKeyHeld[Index];
			GCreationKeyHeld[Index] = bDown;
		}

		if (!GCreationModel.bLoaded)
		{
			return;
		}

		const bool bArrow = Pressed[CreationKeyUp] || Pressed[CreationKeyDown]
			|| Pressed[CreationKeyLeft] || Pressed[CreationKeyRight];

		if (GCreationModel.State == ELXJCreationState::Confirmed)
		{
			// Confirmed keeps the summary on screen; Esc is the only way back to editing.
			if (Pressed[CreationKeyEscape])
			{
				GCreationModel.State = ELXJCreationState::Browsing;
				CreationSetNote(TEXT("已确认  |  confirmed - Esc to edit again"));
			}
			return;
		}

		if (GCreationModel.State == ELXJCreationState::Cancelled)
		{
			// Cancelled is not a dead end: any direction or Enter picks browsing back up.
			if (!bArrow && !Pressed[CreationKeyEnter])
			{
				return;
			}
			GCreationModel.State = ELXJCreationState::Browsing;
		}

		if (Pressed[CreationKeyUp] || Pressed[CreationKeyDown])
		{
			GCreationModel.StepRow(Pressed[CreationKeyUp] ? -1 : 1);
			const FLXJCreationCategory* Category = GCreationModel.CurrentCategory();
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CREATE: row %d/%d %s"), GCreationModel.Row + 1,
				GCreationModel.Table.Categories.Num(), Category ? *Category->Key : TEXT("?"));
		}

		if (Pressed[CreationKeyLeft] || Pressed[CreationKeyRight])
		{
			GCreationModel.StepChoice(Pressed[CreationKeyLeft] ? -1 : 1);
			const FLXJCreationCategory* Category = GCreationModel.CurrentCategory();
			if (Category && GCreationModel.Choices.IsValidIndex(GCreationModel.Row))
			{
				UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CREATE: %s = %s (%d/%d)"), *Category->Key,
					*GCreationModel.CurrentOption(), GCreationModel.Choices[GCreationModel.Row] + 1,
					Category->Options.Num());
			}
		}

		if (Pressed[CreationKeyEnter])
		{
			GCreationModel.Confirm();
			// The line the acceptance check greps for: body=... hair=... face=... hand=... shoes=...
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CREATE: %s"), *GCreationModel.DescribeSelection());
			CreationSetNote(TEXT("已记录选择，角色暂不进场景  |  logged - no character spawned yet"));
		}
		else if (Pressed[CreationKeyEscape])
		{
			GCreationModel.Cancel();
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CREATE: cancelled, back to defaults (%s)"),
				*GCreationModel.DescribeSelection());
			CreationSetNote(TEXT("已取消，恢复默认  |  cancelled - defaults restored"));
		}
	}

	void DrawCreationScreen(UCanvas* Canvas, float ScreenWidth, float ScreenHeight)
	{
		CreationRect(Canvas, 0.f, 0.f, ScreenWidth, ScreenHeight, CreationScrim);

		// Title block: gold song-style header on ink, thin rule under it like a carved plaque.
		CreationText(Canvas, TEXT("创建角色"), ScreenWidth * 0.5f, ScreenHeight * 0.075f, CreationGold, 2.6f, true);
		CreationText(Canvas, TEXT("C R E A T E   C H A R A C T E R"), ScreenWidth * 0.5f,
			ScreenHeight * 0.075f + 46.f, CreationDim, 0.95f, true);
		CreationRect(Canvas, ScreenWidth * 0.5f - 170.f, ScreenHeight * 0.075f + 74.f, 340.f, 1.f, CreationRule);

		if (!GCreationModel.bLoaded)
		{
			CreationText(Canvas, TEXT("创建角色数据不可用"), ScreenWidth * 0.5f, ScreenHeight * 0.44f, CreationGold, 1.4f, true);
			CreationText(Canvas, GCreationModel.LoadError, ScreenWidth * 0.5f, ScreenHeight * 0.44f + 34.f,
				CreationDim, 0.9f, true);
			CreationText(Canvas, TEXT("run: py Tools/creation_data.py"), ScreenWidth * 0.5f,
				ScreenHeight * 0.44f + 58.f, CreationDim, 0.85f, true);
			return;
		}

		const float PanelW = FMath::Clamp(ScreenWidth * 0.32f, 400.f, 560.f);
		const float LeftX = ScreenWidth * 0.5f - PanelW - 18.f;
		const float RightX = ScreenWidth * 0.5f + 18.f;
		const float PanelTop = ScreenHeight * 0.215f;
		const float PanelH = FMath::Clamp(ScreenHeight * 0.44f, 240.f, 380.f);

		// Left column: one row per body part, the selected one lit gold.
		CreationRect(Canvas, LeftX, PanelTop, PanelW, PanelH, CreationPanel);
		CreationRect(Canvas, LeftX, PanelTop, PanelW, 1.f, CreationRule);

		const float Step = FMath::Min((PanelH - 24.f) / FMath::Max(GCreationModel.Table.Categories.Num(), 1), 52.f);
		float RowY = PanelTop + 16.f;
		for (int32 Index = 0; Index < GCreationModel.Table.Categories.Num(); ++Index)
		{
			const FLXJCreationCategory& Category = GCreationModel.Table.Categories[Index];
			const bool bSelected = (Index == GCreationModel.Row);
			const int32 Choice = GCreationModel.Choices.IsValidIndex(Index) ? GCreationModel.Choices[Index] : Category.Default;
			const FString Option = Category.Options.IsValidIndex(Choice) ? Category.Options[Choice] : FString(TEXT("--"));

			if (bSelected)
			{
				CreationRect(Canvas, LeftX + 6.f, RowY - 5.f, PanelW - 12.f, Step - 6.f, CreationSelect);
				CreationRect(Canvas, LeftX + 6.f, RowY - 5.f, 3.f, Step - 6.f, CreationGold);
			}

			CreationText(Canvas, Category.Label, LeftX + 20.f, RowY, bSelected ? CreationGold : CreationDim, 1.f, false);
			CreationText(Canvas, Option, LeftX + 128.f, RowY, bSelected ? CreationInk : CreationDim, 1.f, false);
			CreationText(Canvas, FString::Printf(TEXT("< %d / %d >"), Choice + 1, Category.Options.Num()),
				LeftX + PanelW - 62.f, RowY, bSelected ? CreationGold : CreationDim, 0.9f, true);

			RowY += Step;
		}

		// Right column: what the five parts are, and what this screen deliberately does not do.
		CreationRect(Canvas, RightX, PanelTop, PanelW, PanelH, CreationPanel);
		CreationRect(Canvas, RightX, PanelTop, PanelW, 1.f, CreationRule);

		float TextY = PanelTop + 18.f;
		CreationText(Canvas, TEXT("五体  |  PARTS"), RightX + 22.f, TextY, CreationJade, 0.95f, false);
		TextY += 28.f;
		for (const FLXJCreationCategory& Category : GCreationModel.Table.Categories)
		{
			CreationText(Canvas, FString::Printf(TEXT("%-6s  %2d  options"), *Category.Label,
				Category.Options.Num()), RightX + 22.f, TextY, CreationDim, 0.85f, false);
			TextY += 20.f;
		}

		TextY += 10.f;
		CreationText(Canvas, TEXT("默认值取自 man.chx 的声明。"), RightX + 22.f, TextY, CreationInk, 0.9f, false);
		CreationText(Canvas, TEXT("角色暂不进场景：本界面只记录选择。"), RightX + 22.f, TextY + 22.f, CreationInk, 0.9f, false);
		CreationText(Canvas, TEXT("no 3D preview, no save - see Docs/CREATION-UI.md"), RightX + 22.f,
			PanelTop + PanelH - 24.f, CreationDim, 0.8f, false);

		// Bottom bar: the keys, and the result of the last action.
		const float BarY = ScreenHeight - 84.f;
		CreationRect(Canvas, 0.f, BarY, ScreenWidth, 56.f, CreationPanel);
		CreationRect(Canvas, 0.f, BarY, ScreenWidth, 1.f, CreationRule);

		FString Hint;
		switch (GCreationModel.State)
		{
		case ELXJCreationState::Confirmed:
			Hint = TEXT("已确认  |  Esc 继续修改");
			break;
		case ELXJCreationState::Cancelled:
			Hint = TEXT("已取消  |  按方向键继续");
			break;
		default:
			Hint = TEXT("↑↓ 选行    ←→ 换项    Enter 确认    Esc 恢复默认");
			break;
		}
		CreationText(Canvas, Hint, ScreenWidth * 0.5f, BarY + 9.f, CreationInk, 1.f, true);

		if (CreationNoteAge < 4.f && !CreationNoteText.IsEmpty())
		{
			const float Alpha = FMath::Clamp(1.f - (CreationNoteAge / 4.f), 0.f, 1.f);
			CreationText(Canvas, CreationNoteText, ScreenWidth * 0.5f, BarY + 32.f,
				FLinearColor(CreationGold.R, CreationGold.G, CreationGold.B, Alpha), 0.9f, true);
		}
	}
}

void ALXJHUD::DrawHUD()
{
	Super::DrawHUD();

	if (!Canvas)
	{
		return;
	}

	const float DeltaSeconds = GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.f;

	// Character-creation screen (CVar LingXuJie.ShowCreation) replaces the combat HUD while it is open:
	// a modal screen with the health bar showing through its scrim reads as a bug. Input is polled here
	// because Docs/CREATION-UI.md keeps the screen in the HUD rather than in a new framework.
	if (LXJCreation::IsOpen())
	{
		EnsureCreationData(GetWorld());
		UpdateCreationInput(GetOwningPlayerController(), DeltaSeconds);
		DrawCreationScreen(Canvas, Canvas->ClipX, Canvas->ClipY);
		return;
	}
	ResetCreationKeys();

	// Floating damage numbers: project their world position to the screen every frame.
	for (int32 Index = DamagePopups.Num() - 1; Index >= 0; --Index)
	{
		FDamagePopup& Popup = DamagePopups[Index];
		Popup.Age += DeltaSeconds;
		if (Popup.Age >= Popup.Life)
		{
			DamagePopups.RemoveAt(Index);
			continue;
		}

		const FVector World = Popup.World + FVector(0.f, 0.f, 70.f * (Popup.Age / Popup.Life));
		const FVector Screen = Canvas->Project(World);
		if (Screen.Z <= 0.f)
		{
			continue;
		}

		const float Alpha = 1.f - (Popup.Age / Popup.Life);
		const float Scale = 1.6f * (0.6f + 0.4f * Alpha);
		DrawLabelCentered(Popup.Text, Screen.X, Screen.Y, FLinearColor(1.f, 0.84f, 0.32f, Alpha), Scale);
	}

	const ALXJCharacter* Character = Cast<ALXJCharacter>(GetOwningPawn());
	if (!Character)
	{
		return;
	}

	const float W = Canvas->ClipX;
	const float H = Canvas->ClipY;

	DrawLabel(TEXT("LINGXUJIE  -  P0 COMBAT TEST"), 36.f, 30.f, Gold, 1.25f);

	const ULXJProgressComponent* Progress = Character->GetProgressComponent();
	if (Progress)
	{
		DrawLabel(FString::Printf(TEXT("Lv.%d"), Progress->GetLevel()), 36.f, 62.f, Gold, 1.15f);
		if (Progress->IsMaxLevel())
		{
			DrawLabel(TEXT("EXP   MAX"), 118.f, 64.f, ExpViolet, 1.0f);
		}
		else
		{
			DrawLabel(FString::Printf(TEXT("EXP   %d / %d"),
				FMath::RoundToInt(Progress->GetExperience()),
				FMath::RoundToInt(Progress->GetExperienceToNextLevel())), 118.f, 64.f, ExpViolet, 1.0f);
		}
		DrawBar(118.f, 88.f, 226.f, 10.f, Progress->GetExperiencePercent(), ExpViolet, Back);
	}

	// Level up banner: fades from the progress component's flash timer.
	if (Progress && Progress->GetLevelUpFlashPercent() > 0.f)
	{
		const float Flash = Progress->GetLevelUpFlashPercent();
		const float Alpha = FMath::Min(1.f, Flash * 2.f);
		const FString Banner = FString::Printf(TEXT("LEVEL UP   Lv.%d"), Progress->GetLevel());
		DrawLabelCentered(Banner, W * 0.5f, H * 0.24f - 24.f * Flash, FLinearColor(1.f, 0.86f, 0.36f, Alpha), 2.0f);
	}

	DrawLootFeed(DeltaSeconds, W);

	// Bag + equipment readout. No bag UI yet: auto-equip keeps the best piece worn.
	if (const ULXJInventoryComponent* Inventory = Character->GetInventoryComponent())
	{
		const int32 Stones = Inventory->GetItemCount(LXJItems::SpiritStoneId());
		DrawLabel(FString::Printf(TEXT("LING SHI  %d"), Stones), 44.f, H - 166.f, Gold, 1.0f);
		DrawLabel(FString::Printf(TEXT("BAG  %d / %d"), Inventory->GetUsedSlots(), ULXJInventoryComponent::MaxSlots),
			190.f, H - 166.f, Dim, 1.0f);

		auto SlotName = [](FName ItemId) -> FString
		{
			if (ItemId.IsNone())
			{
				return TEXT("--");
			}
			const FLXJItemDef* Item = LXJItems::Find(ItemId);
			return Item ? Item->DisplayName : ItemId.ToString();
		};

		DrawLabel(FString::Printf(TEXT("W: %s"), *SlotName(Inventory->GetEquippedId(ELXJItemType::Weapon))),
			44.f, H - 188.f, Jade, 0.9f);
		DrawLabel(FString::Printf(TEXT("A: %s"), *SlotName(Inventory->GetEquippedId(ELXJItemType::Armor))),
			264.f, H - 188.f, Jade, 0.9f);
	}

	const ULXJHealthComponent* Health = Character->GetHealthComponent();
	if (Health)
	{
		DrawLabel(FString::Printf(TEXT("HP   %d / %d"), FMath::RoundToInt(Health->GetHealth()), FMath::RoundToInt(Health->GetMaxHealth())),
			44.f, H - 116.f, Paper, 1.0f);
		DrawBar(44.f, H - 96.f, 320.f, 18.f, Health->GetHealthPercent(), HpRed, Back);
	}

	if (const ULXJCombatComponent* Combat = Character->GetCombatComponent())
	{
		DrawLabel(FString::Printf(TEXT("QI   %d / %d"), FMath::RoundToInt(Combat->GetQi()), FMath::RoundToInt(Combat->GetMaxQi())),
			44.f, H - 66.f, Paper, 1.0f);
		DrawBar(44.f, H - 46.f, 320.f, 18.f, Combat->GetQi() / FMath::Max(Combat->GetMaxQi(), 1.f), QiBlue, Back);

		const float SlotW = 132.f;
		const float SlotH = 66.f;
		const float Gap = 14.f;
		const float TotalW = SlotW * 3.f + Gap * 2.f;
		float X = (W - TotalW) * 0.5f;
		const float Y = H - SlotH - 40.f;

		for (int32 Slot = 0; Slot < 3; ++Slot)
		{
			const float Remaining = Combat->GetCooldownRemaining(Slot);
			const float Duration = FMath::Max(Combat->GetCooldownDuration(Slot), 0.01f);
			const float Percent = Remaining > 0.f ? 1.f - (Remaining / Duration) : 1.f;
			const FString KeyLabel = Slot == 0 ? TEXT("LMB/J") : FString::Printf(TEXT("%d"), Slot);
			DrawSlot(X, Y, SlotW, SlotH, Slot, KeyLabel, ULXJCombatComponent::GetSlotName(Slot), Percent, Combat->GetQiCost(Slot));
			X += SlotW + Gap;
		}
	}

	// Crosshair.
	DrawLabelCentered(TEXT("+"), W * 0.5f, H * 0.5f - 14.f, Paper, 1.2f);
}

void ALXJHUD::DrawBar(float X, float Y, float Width, float Height, float Percent, const FLinearColor& Fill, const FLinearColor& BackColor)
{
	DrawRect(BackColor, X, Y, Width, Height);
	DrawRect(Fill, X, Y, Width * FMath::Clamp(Percent, 0.f, 1.f), Height);
}

void ALXJHUD::DrawSlot(float X, float Y, float W, float H, int32 SlotIndex, const FString& KeyLabel, const FString& Name, float CooldownPercent, int32 QiCost)
{
	DrawRect(Back, X, Y, W, H);
	DrawRect(FLinearColor(0.10f, 0.12f, 0.16f, 0.9f), X, Y, W, 20.f);

	// Cooldown sweep: remaining time darkens the lower part of the slot.
	if (CooldownPercent < 1.f)
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), X, Y + H * CooldownPercent, W, H * (1.f - CooldownPercent));
	}

	DrawLabel(KeyLabel, X + 8.f, Y + 2.f, Gold, 0.9f);
	DrawLabel(Name, X + 8.f, Y + 26.f, Paper, 0.95f);
	DrawLabel(FString::Printf(TEXT("QI %d"), QiCost), X + 8.f, Y + 46.f, Dim, 0.8f);
}

void ALXJHUD::DrawLabel(const FString& TextValue, float X, float Y, const FLinearColor& Color, float Scale)
{
	UFont* Font = GEngine ? GEngine->GetSmallFont() : nullptr;
	if (!Font || !Canvas)
	{
		return;
	}
	FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(TextValue), Font, Color);
	Item.Scale = FVector2D(Scale, Scale);
	Canvas->DrawItem(Item);
}

void ALXJHUD::DrawLabelCentered(const FString& TextValue, float CenterX, float Y, const FLinearColor& Color, float Scale)
{
	UFont* Font = GEngine ? GEngine->GetSmallFont() : nullptr;
	if (!Font || !Canvas)
	{
		return;
	}
	FCanvasTextItem Item(FVector2D(CenterX - TextValue.Len() * 3.2f * Scale, Y), FText::FromString(TextValue), Font, Color);
	Item.Scale = FVector2D(Scale, Scale);
	Canvas->DrawItem(Item);
}
