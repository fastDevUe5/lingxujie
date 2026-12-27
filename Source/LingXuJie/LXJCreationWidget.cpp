#include "LXJCreationWidget.h"

#include "Animation/SkeletalMeshActor.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Blueprint/WidgetTree.h"
#include "Brushes/SlateColorBrush.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/EditableTextBox.h"
#include "Components/Image.h"
#include "Components/SizeBox.h"
#include "Engine/Texture2D.h"
#include "Styling/SlateBrush.h"
#include "Styling/SlateTypes.h"
#include "Sound/SlateSound.h"
#include "Sound/SoundBase.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Components/Slider.h"
#include "Components/TextBlock.h"
#include "Components/InputComponent.h"
#include "Engine/Engine.h"
#include "Engine/DataTable.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerInput.h"
#include "GameFramework/PlayerController.h"
#include "LXJCharMakeController.h"
#include "LXJCharMakePawn.h"
#include "LXJCharMakeTable.h"
#include "LXJDialogDrag.h"
#include "LXJCharacter.h"
#include "LXJFlowSubsystem.h"
#include "LXJFrontEndModes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Styling/SlateTypes.h"

namespace
{
	const FLinearColor PanelBack(0.03f, 0.04f, 0.06f, 0.86f);
	const FLinearColor PanelGold(0.96f, 0.82f, 0.46f, 1.f);
	const FLinearColor PanelInk(0.90f, 0.92f, 0.96f, 1.f);
	const FLinearColor PanelDim(0.55f, 0.60f, 0.70f, 1.f);

	// LXJ-500: the fixed client's UI atlas (Image/2D/1.tif = RGBA page 0). The decoded $CHARMAKEDLG
	// script addresses it as #BASICIMAGE ( page x1 y1 x2 y2 ); page 0 is 1.tif. The fourth TIFF channel
	// is alpha (ExtraSamples=0; measured: dialog body 76,76,76 alpha 179, arrow outside alpha 0).
	// The atlas is imported once as /Game/UI/CharMake/T_CharMakeAtlas; every widget picks its rect below.
	constexpr float AtlasSize = 1024.f;
	const FBox2D ButtonNormalRect(FVector2D(791.f, 152.f), FVector2D(847.f, 171.f));
	const FBox2D ButtonHoverRect(FVector2D(791.f, 171.f), FVector2D(847.f, 190.f));
	const FBox2D ButtonPressedRect(FVector2D(791.f, 191.f), FVector2D(847.f, 209.f));

	// LXJ-514: the fixed client's left-side helper 香香 (Image/InterfaceScript/Helper.bin $HELPER) and
	// its weapon speech balloon (Image/InterfaceScript/34.bin $HELPERSPEECHDLG), decoded by
	// Tools/prepare_helper_ui.py into Assets/UI/char_make/helper_ui.json. The constants below are
	// that JSON's values. Helper.bin: #SCREENBASE 4 #WINDOWBASE 4 #OFFSET 10 116
	// #HELPERINFO 10 500 60 80 5000, $MOTION 0 = six #ADDSPRITE 22 rects (60x80) delay 100.
	// Anchor 4 is the left-middle anchor (0, H/2): (10, 0.5H + 116) = (10, 500) on 1024x768, which is
	// exactly #HELPERINFO's x/y. Image index 22 = ./image/2D/helper.tif (Image/image_path.bin).
	constexpr int32 HelperFrameCount = 6;
	constexpr float HelperFrameSeconds = 0.1f;
	constexpr float HelperSpriteWidth = 60.f;
	constexpr float HelperSpriteHeight = 80.f;
	const FBox2D HelperFrameRects[HelperFrameCount] = {
		FBox2D(FVector2D(67.f, 25.f), FVector2D(127.f, 105.f)),
		FBox2D(FVector2D(131.f, 25.f), FVector2D(191.f, 105.f)),
		FBox2D(FVector2D(195.f, 25.f), FVector2D(255.f, 105.f)),
		FBox2D(FVector2D(259.f, 25.f), FVector2D(319.f, 105.f)),
		FBox2D(FVector2D(323.f, 25.f), FVector2D(383.f, 105.f)),
		FBox2D(FVector2D(387.f, 25.f), FVector2D(447.f, 105.f)),
	};
	// 34.bin $HELPERSPEECHDLG: #POINT 100 100 225 391, #SCREENBASE 4 #WINDOWBASE 4 #OFFSET 10 -50
	// (left-middle anchor -> (10, 0.5H - 50) = (10, 334) on 1024x768), #ACTIVE 0, #AUTOCLOSE 0,
	// #LINEHEIGHT 20, #TEXTRECT 10 15 202 385, #BALLOONIMAGEBORDER 8. The nine balloon pieces
	// (atlas 1.tif rects at (555..575, 393..415)) are folded by Tools/prepare_helper_ui.py into the
	// 33x33 9-slice tile T_HelperBalloon (border 8 -> margin 8/33); the tail stays an atlas rect.
	// $BTN HSI_EXITBTN 13x13 (normal / over / press) is at the balloon's top-right corner.
	constexpr float HelperSpeechWidth = 225.f;
	constexpr float HelperSpeechHeight = 391.f;
	constexpr float HelperBalloonTile = 33.f;
	constexpr float HelperBalloonMargin = 8.f / 33.f;
	const FBox2D BalloonTailRect(FVector2D(579.f, 393.f), FVector2D(594.f, 409.f));
	const FBox2D ExitNormalRect(FVector2D(925.f, 11.f), FVector2D(938.f, 24.f));
	const FBox2D ExitOverRect(FVector2D(925.f, 24.f), FVector2D(938.f, 37.f));
	const FBox2D ExitPressRect(FVector2D(925.f, 37.f), FVector2D(938.f, 50.f));
	// The client's option table (char_make_options.tsv, dwHelperData): the speech page a weapon row
	// opens through HELPERMGR->ChangeSpeechDlg(option->dwHelperData, FALSE): 剑2 拳4 刀3 枪5 弓6 暗器7.
	const int32 WeaponHelperData[6] = { 2, 4, 3, 5, 6, 7 };

	FSlateBrush MakeSpriteBrush(UTexture2D* Texture, const FVector2D& TextureSize, const FBox2D& Rect)
	{
		FSlateBrush Brush;
		Brush.SetResourceObject(Texture);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.ImageSize = FVector2D(Rect.GetSize());
		Brush.SetUVRegion(FBox2D(FVector2D(Rect.Min.X / TextureSize.X, Rect.Min.Y / TextureSize.Y),
			FVector2D(Rect.Max.X / TextureSize.X, Rect.Max.Y / TextureSize.Y)));
		return Brush;
	}

	FSlateBrush MakeAtlasBrush(UTexture2D* Atlas, const FBox2D& Rect)
	{
		FSlateBrush Brush;
		Brush.SetResourceObject(Atlas);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.ImageSize = FVector2D(Rect.GetSize());
		Brush.SetUVRegion(FBox2D(FVector2D(Rect.Min.X / AtlasSize, Rect.Min.Y / AtlasSize),
			FVector2D(Rect.Max.X / AtlasSize, Rect.Max.Y / AtlasSize)));
		return Brush;
	}

	UImage* MakeAtlasImage(UWidgetTree* Tree, UTexture2D* Atlas, const FBox2D& Rect, FName WidgetName)
	{
		UImage* Image = Tree->ConstructWidget<UImage>(UImage::StaticClass(), WidgetName);
		Image->SetBrush(MakeAtlasBrush(Atlas, Rect));
		Image->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Image;
	}

	// LXJ-506: a whole-texture UImage (the client's login bars are 1024x128 RGBA textures, not atlas rects).
	UImage* MakeFullTextureImage(UWidgetTree* Tree, UTexture2D* Texture, FName WidgetName)
	{
		UImage* Image = Tree->ConstructWidget<UImage>(UImage::StaticClass(), WidgetName);
		FSlateBrush Brush;
		Brush.SetResourceObject(Texture);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.ImageSize = FVector2D(1024.f, 128.f);
		Image->SetBrush(Brush);
		Image->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Image;
	}

	FButtonStyle MakeAtlasButtonStyle(UTexture2D* Atlas, const FBox2D& Normal, const FBox2D& Hovered,
		const FBox2D& Pressed)
	{
		FButtonStyle Style = FButtonStyle::GetDefault();
		Style.SetNormal(MakeAtlasBrush(Atlas, Normal));
		Style.SetHovered(MakeAtlasBrush(Atlas, Hovered));
		Style.SetPressed(MakeAtlasBrush(Atlas, Pressed));
		Style.SetDisabled(MakeAtlasBrush(Atlas, Normal));
		Style.SetNormalForeground(FSlateColor(PanelInk));
		Style.SetHoveredForeground(FSlateColor(PanelGold));
		Style.SetPressedForeground(FSlateColor(PanelGold));
		Style.SetDisabledForeground(FSlateColor(PanelDim));
		return Style;
	}

	UTextBlock* MakeText(UWidgetTree* Tree, const FString& Text, const FLinearColor& Color, int32 Size,
		FName WidgetName = NAME_None)
	{
		UTextBlock* Block = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), WidgetName);
		Block->SetText(FText::FromString(Text));
		Block->SetColorAndOpacity(FSlateColor(Color));
		FSlateFontInfo Font = Block->GetFont();
		Font.Size = Size;
		Block->SetFont(Font);
		// The client draws every label white with a (1,1) black shadow (#FGCOLOR 255,255,255 / #SHADOW 1).
		Block->SetShadowOffset(FVector2D(1.f, 1.f));
		Block->SetShadowColorAndOpacity(FLinearColor(0.04f, 0.04f, 0.04f, 1.f));
		// Labels never take the mouse: only buttons, the text box and the sliders are hit-testable.
		Block->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Block;
	}

	/** Absolute placement inside the 251x389 dialog, in the client script's own pixel coordinates. */
	void Place(UCanvasPanel* Canvas, UWidget* Child, float X, float Y, float Width, float Height)
	{
		if (!Canvas || !Child)
		{
			return;
		}
		if (UCanvasPanelSlot* Slot = Canvas->AddChildToCanvas(Child))
		{
			Slot->SetAnchors(FAnchors(0.f, 0.f));
			Slot->SetAlignment(FVector2D(0.f, 0.f));
			Slot->SetPosition(FVector2D(X, Y));
			Slot->SetSize(FVector2D(Width, Height));
			Slot->SetAutoSize(false);
		}
	}

	/** Caption button skinned with the client's 56x19 button image (normal / hover / pressed). */
	UButton* MakePanelButton(UWidgetTree* Tree, UTexture2D* Atlas, const FString& Caption, int32 FontSize,
		FName WidgetName)
	{
		// Mouse-only button (ULXJPanelButton calls the protected InitIsFocusable(false) in its constructor).
		UButton* Button = Tree->ConstructWidget<ULXJPanelButton>(ULXJPanelButton::StaticClass(), WidgetName);
		if (Atlas)
		{
			Button->SetStyle(MakeAtlasButtonStyle(Atlas, ButtonNormalRect, ButtonHoverRect, ButtonPressedRect));
		}
		else
		{
			FButtonStyle Style = FButtonStyle::GetDefault();
			Style.SetNormal(FSlateColorBrush(FLinearColor(0.10f, 0.11f, 0.14f, 0.90f)));
			Style.SetHovered(FSlateColorBrush(FLinearColor(0.22f, 0.19f, 0.14f, 0.96f)));
			Style.SetPressed(FSlateColorBrush(FLinearColor(0.34f, 0.27f, 0.14f, 1.f)));
			Style.SetDisabled(FSlateColorBrush(FLinearColor(0.07f, 0.07f, 0.09f, 0.60f)));
			Style.SetNormalForeground(FSlateColor(PanelInk));
			Style.SetHoveredForeground(FSlateColor(PanelGold));
			Style.SetPressedForeground(FSlateColor(PanelGold));
			Style.SetDisabledForeground(FSlateColor(PanelDim));
			Button->SetStyle(Style);
		}
		if (UTextBlock* Label = MakeText(Tree, Caption, PanelInk, FontSize))
		{
			Label->SetJustification(ETextJustify::Center);
			Button->SetContent(Label);
		}
		return Button;
	}

	// LXJ-543: fixed CharMakeNewDlg #BTNCLICKSOUND ids resolve through SoundList.bin:
	// 55 -> interface\IN_Ch_up.wav -> /Game/Replica/Audio/Loose/interface/in_ch_up.
	// The official UMG path is the button style's ClickedSlateSound (SButton plays it via
	// FSlateApplication::PlaySound on click; SlateTypes.h SetClickedSound / SlateSound.h).
	void CreationSetButtonClickSound(UButton* Button, const TCHAR* SoundPath)
	{
		if (!Button)
		{
			return;
		}
		USoundBase* Sound = LoadObject<USoundBase>(nullptr, SoundPath);
		FButtonStyle Style = Button->GetStyle();
		FSlateSound ClickedSound;
		ClickedSound.SetResourceObject(Sound);
		Style.SetClickedSound(ClickedSound);
		Button->SetStyle(Style);
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: click sound %s = %s"), *Button->GetName(),
			*GetNameSafe(Button->GetStyle().ClickedSlateSound.GetResourceObject()));
	}

	/** The client's 22x19 leaf arrow images, left (604..626) or right (627..649), three states each. */
	UButton* MakeArrowButton(UWidgetTree* Tree, UTexture2D* Atlas, bool bRight, FName WidgetName)
	{
		UButton* Button = nullptr;
		if (!Atlas)
		{
			Button = MakePanelButton(Tree, Atlas, bRight ? TEXT("›") : TEXT("‹"), 10, WidgetName);
		}
		else
		{
			Button = Tree->ConstructWidget<ULXJPanelButton>(ULXJPanelButton::StaticClass(), WidgetName);
			const float X1 = bRight ? 627.f : 604.f;
			Button->SetStyle(MakeAtlasButtonStyle(Atlas,
				FBox2D(FVector2D(X1, 612.f), FVector2D(X1 + 22.f, 631.f)),
				FBox2D(FVector2D(X1, 631.f), FVector2D(X1 + 22.f, 650.f)),
				FBox2D(FVector2D(X1, 650.f), FVector2D(X1 + 22.f, 669.f))));
		}
		// Fixed script: the 8 active option arrows all carry #BTNCLICKSOUND 55 (the commented
		// cloth/boot rows are not built here, and Create/Cancel/OverlapCheck have no sound field).
		CreationSetButtonClickSound(Button, TEXT("/Game/Replica/Audio/Loose/interface/in_ch_up.in_ch_up"));
		return Button;
	}
}

void ULXJCreationWidget::SetOptionTable(UDataTable* InTable)
{
	OptionTable = InTable;
	RefreshRows();

	const int32 TotalRows = OptionTable ? OptionTable->GetRowMap().Num() : 0;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: panel bound to %s (%d row(s) from the DataTable)"),
		OptionTable ? *OptionTable->GetName() : TEXT("no table"), TotalRows);
}

FName ULXJCreationWidget::OptionRowName(int32 GroupIndex, int32 Index) const
{
	// The table stores both sexes explicitly. HairGroup/FaceGroup are shared with the preview so both
	// sides always resolve the same rows after a sex change.
	FName GroupKey;
	switch (GroupIndex)
	{
	case 0: GroupKey = FName(TEXT("sex")); break;
	case 1: GroupKey = FLXJCharacterDef::HairGroup(Sex); break;
	case 2: GroupKey = FLXJCharacterDef::FaceGroup(Sex); break;
	case 3: GroupKey = FName(TEXT("weapon")); break;
	default: return NAME_None;
	}
	return FName(*FString::Printf(TEXT("%s_%02d"), *GroupKey.ToString(), Index));
}

int32 ULXJCreationWidget::GetOptionCount(int32 GroupIndex) const
{
	if (!OptionTable || GroupIndex < 0 || GroupIndex >= 4)
	{
		return 0;
	}

	int32 Count = 0;
	while (Count < 64)
	{
		const FName RowName = OptionRowName(GroupIndex, Count);
		if (RowName.IsNone() ||
			!OptionTable->FindRow<FCharMakeOptionRow>(RowName, TEXT("ULXJCreationWidget"), false))
		{
			break;
		}
		++Count;
	}
	return Count;
}

void ULXJCreationWidget::SetName(const FString& InName)
{
	Name = InName;
	if (NameBox && NameBox->GetText().ToString() != Name)
	{
		NameBox->SetText(FText::FromString(Name));
	}
}

FString ULXJCreationWidget::GetName() const
{
	return NameBox ? NameBox->GetText().ToString() : Name;
}

void ULXJCreationWidget::SetHeight(float InHeight)
{
	Height = FMath::Clamp(InHeight, 0.f, 1.f);
	RefreshRows();
}

void ULXJCreationWidget::SetBuild(float InBuild)
{
	Build = FMath::Clamp(InBuild, 0.f, 1.f);
	RefreshRows();
}

void ULXJCreationWidget::StepRow(int32 Delta)
{
	const TCHAR* RowLabelsText[RowCount] = {
		TEXT("性别"), TEXT("发型"), TEXT("脸型"), TEXT("武器"), TEXT("身高"), TEXT("体型")
	};

	SelectedRow = (SelectedRow + Delta + RowCount) % RowCount;
	RefreshRows();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: row %d/%d %s -> %s"),
		SelectedRow + 1, RowCount, RowLabelsText[SelectedRow], *DescribeSelection());
}

void ULXJCreationWidget::StepChoice(int32 Delta)
{
	const uint8 PreviousWeapon = Weapon;
	bool bChanged = false;
	if (SelectedRow >= 0 && SelectedRow < 4)
	{
		const int32 Count = GetOptionCount(SelectedRow);
		if (Count > 0)
		{
			if (SelectedRow == 0)
			{
				// The client's ReplaceCharMakeInfo: a real sex change resets hair and face; reselecting the
				// same sex must not touch them.
				const uint8 NextSex = static_cast<uint8>((Sex + Delta + Count) % Count);
				if (NextSex != Sex)
				{
					FLXJCharacterDef State;
					State.Sex = Sex;
					State.SetSex(NextSex);
					Sex = State.Sex;
					Hair = State.Hair;
					Face = State.Face;
					bChanged = true;
				}
			}
			else
			{
				uint8* Choices[] = { &Sex, &Hair, &Face, &Weapon };
				uint8& Choice = *Choices[SelectedRow];
				const uint8 Next = static_cast<uint8>((Choice + Delta + Count) % Count);
				if (Next != Choice)
				{
					Choice = Next;
					bChanged = true;
				}
			}
		}
	}
	else if (SelectedRow == 4)
	{
		const float Next = FMath::Clamp(Height + Delta * 0.05f, 0.f, 1.f);
		bChanged = !FMath::IsNearlyEqual(Next, Height);
		Height = Next;
	}
	else if (SelectedRow == 5)
	{
		const float Next = FMath::Clamp(Build + Delta * 0.05f, 0.f, 1.f);
		bChanged = !FMath::IsNearlyEqual(Next, Build);
		Build = Next;
	}

	RefreshRows();
	if (bChanged)
	{
		ApplyToPreview();
		// LXJ-514: CE_WEAPON in the client's ReplaceCharMakeInfo: HELPERMGR->SetActive(TRUE); if the
		// speech list is empty (dialog closed) ChangeSpeechDlg(option->dwHelperData, FALSE).
		if (Weapon != PreviousWeapon && HelperSpeechPage == 0)
		{
			ShowHelperSpeech(Weapon);
		}
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: %s"), *DescribeSelection());
	}
}

void ULXJCreationWidget::ResetSelection()
{
	// LXJ-514: the client releases the helper manager when the creation state ends (CCharMake
	// Release: HELPERMGR->Release()): the speech balloon closes with the reset.
	HideHelperSpeech();
	SelectedRow = 0;
	Sex = Hair = Face = Weapon = 0;
	Height = Build = 0.5f;
	Name.Empty();
	if (NameBox)
	{
		NameBox->ClearError();
	}
	if (StatusText)
	{
		StatusText->SetText(FText::GetEmpty());
	}
	RefreshRows();
	ApplyToPreview();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: cancel -> %s"), *GetDefinition().ToLogString());
}

FLXJCharacterDef ULXJCreationWidget::GetDefinition() const
{
	FLXJCharacterDef Definition;
	Definition.SetName(GetName());
	Definition.Sex = Sex;
	Definition.Hair = Hair;
	Definition.Face = Face;
	Definition.Weapon = Weapon;
	Definition.Height = Height;
	Definition.Build = Build;
	return Definition;
}

FString ULXJCreationWidget::DescribeSelection() const
{
	switch (SelectedRow)
	{
	case 0: return OptionLabel(0, Sex).ToString();
	case 1: return OptionLabel(1, Hair).ToString();
	case 2: return OptionLabel(2, Face).ToString();
	case 3: return OptionLabel(3, Weapon).ToString();
	case 4: return FString::Printf(TEXT("height %.2f"), Height);
	case 5: return FString::Printf(TEXT("build %.2f"), Build);
	default: return FString();
	}
}

FText ULXJCreationWidget::OptionLabel(int32 GroupIndex, uint8 Index) const
{
	const FName RowName = OptionRowName(GroupIndex, Index);
	if (OptionTable && !RowName.IsNone())
	{
		if (const FCharMakeOptionRow* Row = OptionTable->FindRow<FCharMakeOptionRow>(
				RowName, TEXT("ULXJCreationWidget"), false))
		{
			return FText::FromString(Row->Label);
		}
	}
	return FText::FromString(TEXT("--"));
}

void ULXJCreationWidget::SetSelection(uint8 InSex, uint8 InHair, uint8 InFace, uint8 InWeapon)
{
	const uint8 PreviousWeapon = Weapon;
	FLXJCharacterDef State;
	State.Sex = Sex;
	State.SetSex(InSex);
	const bool bSexChanged = State.Sex != Sex;
	Sex = State.Sex;
	Hair = bSexChanged ? State.Hair : InHair;
	Face = bSexChanged ? State.Face : InFace;
	Weapon = InWeapon;
	RefreshRows();
	ApplyToPreview();
	// LXJ-514: same CE_WEAPON helper rule as StepChoice (used by the panel check and the flow).
	if (Weapon != PreviousWeapon && HelperSpeechPage == 0)
	{
		ShowHelperSpeech(Weapon);
	}
}

void ULXJCreationWidget::SetHelperSpriteFrame(int32 Frame)
{
	if (!HelperSprite)
	{
		return;
	}
	UTexture2D* Texture = Cast<UTexture2D>(HelperSprite->GetBrush().GetResourceObject());
	if (!Texture)
	{
		return;
	}
	HelperFrame = ((Frame % HelperFrameCount) + HelperFrameCount) % HelperFrameCount;
	HelperSprite->SetBrush(MakeSpriteBrush(Texture, FVector2D(512.f, 128.f), HelperFrameRects[HelperFrame]));
}

void ULXJCreationWidget::ShowHelperSpeech(uint8 ForWeapon)
{
	const int32 Page = ForWeapon < 6 ? WeaponHelperData[ForWeapon] : 0;
	if (Page <= 0)
	{
		return;
	}
	HelperSpeechPage = Page;
	if (HelperSpeech)
	{
		HelperSpeech->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	}
	// The texts live in Image/Helper_Msg.bin (CMHFile base 15042016, unknown AES key, blocked in the
	// research area): the text block stays empty, nothing is invented.
	if (HelperSpeechText)
	{
		HelperSpeechText->SetText(FText::GetEmpty());
	}
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] HELPER: speech page %d opened (weapon %d helper data)"),
		Page, static_cast<int32>(ForWeapon));
}

void ULXJCreationWidget::HideHelperSpeech()
{
	const int32 Page = HelperSpeechPage;
	HelperSpeechPage = 0;
	if (HelperSpeech)
	{
		HelperSpeech->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (Page != 0)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] HELPER: speech page %d closed"), Page);
	}
}

void ULXJCreationWidget::OnHelperSpeechClose()
{
	HideHelperSpeech();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: helper speech close button"));
}

void ULXJCreationWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (!HelperSprite)
	{
		return;
	}
	HelperAnimTime += InDeltaTime;
	bool bAdvanced = false;
	while (HelperAnimTime >= HelperFrameSeconds)
	{
		HelperAnimTime -= HelperFrameSeconds;
		bAdvanced = true;
	}
	if (bAdvanced)
	{
		SetHelperSpriteFrame(HelperFrame + 1);
	}
}

bool ULXJCreationWidget::TryCommit()
{
	const FLXJCharacterDef Definition = GetDefinition();
	if (!Definition.HasValidName())
	{
		if (StatusText)
		{
			StatusText->SetText(FText::FromString(TEXT("请先输入角色名称")));
		}
		if (NameBox)
		{
			NameBox->SetError(FText::FromString(TEXT("请先输入角色名称")));
		}
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: create blocked - name is empty"));
		return false;
	}

	if (NameBox)
	{
		NameBox->ClearError();
	}
	if (StatusText)
	{
		StatusText->SetText(FText::GetEmpty());
	}

	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(this);
	if (!Flow)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: create blocked - flow subsystem missing"));
		return false;
	}

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: confirm %s"), *Definition.ToLogString());
	if (!Flow->CommitCharacter(Definition))
	{
		if (NameBox)
		{
			NameBox->SetError(FText::FromString(TEXT("角色已满，不可再创建。")));
		}
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: create blocked - character roster is full"));
		return false;
	}
	return true;
}

void ULXJCreationWidget::ApplyToPreview()
{
	if (UWorld* World = GetWorld())
	{
		if (ALXJCharMakeGameMode* Mode = World->GetAuthGameMode<ALXJCharMakeGameMode>())
		{
			Mode->ApplyAppearance(GetDefinition());
		}
	}
}

void ULXJCreationWidget::OnSexLeft() { SelectedRow = 0; StepChoice(-1); }
void ULXJCreationWidget::OnSexRight() { SelectedRow = 0; StepChoice(1); }
void ULXJCreationWidget::OnHairLeft() { SelectedRow = 1; StepChoice(-1); }
void ULXJCreationWidget::OnHairRight() { SelectedRow = 1; StepChoice(1); }
void ULXJCreationWidget::OnFaceLeft() { SelectedRow = 2; StepChoice(-1); }
void ULXJCreationWidget::OnFaceRight() { SelectedRow = 2; StepChoice(1); }
void ULXJCreationWidget::OnWeaponLeft() { SelectedRow = 3; StepChoice(-1); }
void ULXJCreationWidget::OnWeaponRight() { SelectedRow = 3; StepChoice(1); }

void ULXJCreationWidget::OnHeightChanged(float Value)
{
	if (bSyncingControls)
	{
		return;
	}
	SelectedRow = 4;
	Height = FMath::Clamp(Value, 0.f, 1.f);
	RefreshRows();
	ApplyToPreview();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: height %.2f (scale %.2fx)"), Height, 0.9f + Height * 0.2f);
}

void ULXJCreationWidget::OnBuildChanged(float Value)
{
	if (bSyncingControls)
	{
		return;
	}
	SelectedRow = 5;
	Build = FMath::Clamp(Value, 0.f, 1.f);
	RefreshRows();
	ApplyToPreview();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: build %.2f (scale %.2fx)"), Build, 0.9f + Build * 0.2f);
}

void ULXJCreationWidget::OnNameChanged(const FText& Text)
{
	Name = Text.ToString();
	if (NameBox)
	{
		NameBox->ClearError();
	}
	if (StatusText)
	{
		StatusText->SetText(FText::GetEmpty());
	}
}

void ULXJCreationWidget::OnCreateClicked()
{
	TryCommit();
}

void ULXJCreationWidget::OnCancelClicked()
{
	ResetSelection();
}

TSharedRef<SWidget> ULXJCreationWidget::RebuildWidget()
{
	BuildTree();
	return Super::RebuildWidget();
}

void ULXJCreationWidget::NativeConstruct()
{
	Super::NativeConstruct();

	// A panel placed in the map (editor preview) has no GameMode to hand it the table, so load the official
	// asset here. The GameMode still overrides it with SetOptionTable in PIE.
	if (!OptionTable)
	{
		OptionTable = LoadObject<UDataTable>(nullptr,
			TEXT("/Game/UI/DT_CharMakeOptions.DT_CharMakeOptions"));
	}
	RefreshRows();
}

void ULXJCreationWidget::BuildTree()
{
	if (!WidgetTree || WidgetTree->RootWidget || NameBox)
	{
		return;
	}

	// A panel placed in the map is initialised in the editor, where no GameMode hands it a table. Load the
	// official asset here so the editor preview shows the real option labels, not "--".
	if (!OptionTable)
	{
		OptionTable = LoadObject<UDataTable>(nullptr,
			TEXT("/Game/UI/DT_CharMakeOptions.DT_CharMakeOptions"));
	}

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), FName(TEXT("CreationRoot")));
	Root->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	WidgetTree->RootWidget = Root;

	// LXJ-506: the client's two login bars (CCharMake::AfterRender): top at (0,0), bottom at (0,640) on the
	// 1024x768 design screen, each 1024x128 RGBA (only the 76 px band in the image is opaque). They are
	// added before the dialog so the dialog draws on top of the bottom bar, and stretch to the viewport width.
	if (UTexture2D* BarTopTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarTop.T_LoginBarTop")))
	{
		UImage* BarTop = MakeFullTextureImage(WidgetTree, BarTopTexture, FName(TEXT("LoginBarTop")));
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarTop))
		{
			BarSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 0.f));
			BarSlot->SetOffsets(FMargin(0.f, 0.f, 0.f, 128.f));
		}
	}
	if (UTexture2D* BarBottomTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarBottom.T_LoginBarBottom")))
	{
		UImage* BarBottom = MakeFullTextureImage(WidgetTree, BarBottomTexture, FName(TEXT("LoginBarBottom")));
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarBottom))
		{
			BarSlot->SetAnchors(FAnchors(0.f, 1.f, 1.f, 1.f));
			// CanvasPanelSlot: for a non-stretched axis Offsets.Top is the position delta and Offsets.Bottom the size;
			// a bottom anchor at (0,1) with (Top=-128, Bottom=0) measured height 0 in SlateInspector.
			BarSlot->SetOffsets(FMargin(0.f, -128.f, 0.f, 128.f));
		}
	}

	// LXJ-588: CharMakeNewDlg #POINT 772 0 251 389 starts at y=0 and #OFFSET -15 90, so it is anchored
	// top-right with content-space offset (-15, +90): top y=90, right margin 15 at 1440x900 (reference 07's
	// window top is ~112 including the Windows title bar).  The old bottom-right (1,1)/(-15,-90) reading was
	// inferred without source evidence and put the panel at y~421.  The root stays non-hit-testable so the
	// 3D viewport still receives camera drag/wheel outside the controls.
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), FName(TEXT("CreationDialogSize")));
	Box->SetWidthOverride(251.f);
	Box->SetHeightOverride(389.f);
	Box->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	if (UCanvasPanelSlot* DialogSlot = Root->AddChildToCanvas(Box))
	{
		DialogSlot->SetAnchors(FAnchors(1.f, 0.f));
		DialogSlot->SetAlignment(FVector2D(1.f, 0.f));
		DialogSlot->SetPosition(FVector2D(-15.f, 90.f));
		DialogSlot->SetSize(FVector2D(251.f, 389.f));
		DialogSlot->SetAutoSize(false);
	}

	// LXJ-500: the dialog plate is the client atlas rect (253,0)-(504,389) from T_CharMakeAtlas.
	// Its body is semi-transparent (measured alpha 179), so the 3D scene shows through as in the client.
	UTexture2D* Atlas = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_CharMakeAtlas.T_CharMakeAtlas"));

	// LXJ-514: the left-side helper 香香 ($HELPER, Anchor 4 = left-middle): T_HelperSprite (helper.tif,
	// 512x128, six 60x80 frames, 100 ms each) at anchor + (10, 116). Advanced in NativeTick.
	if (UTexture2D* HelperTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_HelperSprite.T_HelperSprite")))
	{
		UImage* Helper = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), FName(TEXT("HelperSprite")));
		Helper->SetBrush(MakeSpriteBrush(HelperTexture, FVector2D(512.f, 128.f), HelperFrameRects[0]));
		Helper->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		if (UCanvasPanelSlot* HelperSlot = Root->AddChildToCanvas(Helper))
		{
			HelperSlot->SetAnchors(FAnchors(0.f, 0.5f));
			HelperSlot->SetAlignment(FVector2D(0.f, 0.f));
			HelperSlot->SetPosition(FVector2D(10.f, 116.f));
			HelperSlot->SetSize(FVector2D(HelperSpriteWidth, HelperSpriteHeight));
			HelperSlot->SetAutoSize(false);
		}
		HelperSprite = Helper;
		HelperFrame = 0;
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] HELPER: T_HelperSprite missing"));
	}

	// LXJ-514: the weapon speech balloon ($HELPERSPEECHDLG): left-middle anchor + (10, -50), 225x391,
	// #ACTIVE 0 (collapsed until a weapon change opens a speech page). White 9-slice balloon from the
	// atlas (border 8) + tail. The tail's exact placement is not in the script (bottom edge here);
	// the script's close-button #POINT 295 0 lies outside the 225-wide balloon, so the 13x13 button
	// sits at the top-right corner instead - both are inferred (LXJ-514 blind spots). The text area
	// (#TEXTRECT 10 15 202 385, #LINEHEIGHT 20) stays empty: the dialogue texts live in
	// Image/Helper_Msg.bin (CMHFile base 15042016, unknown key, blocked in the research area).
	{
		UCanvasPanel* Speech = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),
			FName(TEXT("HelperSpeech")));
		Speech->SetVisibility(ESlateVisibility::Collapsed);
		if (UCanvasPanelSlot* SpeechSlot = Root->AddChildToCanvas(Speech))
		{
			SpeechSlot->SetAnchors(FAnchors(0.f, 0.5f));
			SpeechSlot->SetAlignment(FVector2D(0.f, 0.f));
			SpeechSlot->SetPosition(FVector2D(10.f, -50.f));
			SpeechSlot->SetSize(FVector2D(HelperSpeechWidth, HelperSpeechHeight));
			SpeechSlot->SetAutoSize(false);
		}
		HelperSpeech = Speech;
		if (UTexture2D* BalloonTexture = LoadObject<UTexture2D>(nullptr,
			TEXT("/Game/UI/CharMake/T_HelperBalloon.T_HelperBalloon")))
		{
			// T_HelperBalloon: 33x33 9-slice tile (8 px border + 17 px centre + 8 px border) drawn as a
			// Box brush so the white fill stays solid under Slate's bilinear filter (the raw 1-px atlas
			// strips diluted it to a translucent haze: measured in the first PIE shot).
			FSlateBrush BalloonBrush;
			BalloonBrush.SetResourceObject(BalloonTexture);
			BalloonBrush.DrawAs = ESlateBrushDrawType::Box;
			BalloonBrush.ImageSize = FVector2D(HelperBalloonTile, HelperBalloonTile);
			BalloonBrush.Margin = FMargin(HelperBalloonMargin, HelperBalloonMargin, HelperBalloonMargin, HelperBalloonMargin);
			UImage* Balloon = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), FName(TEXT("HelperBalloon")));
			Balloon->SetBrush(BalloonBrush);
			Balloon->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
			Place(Speech, Balloon, 0.f, 0.f, HelperSpeechWidth, HelperSpeechHeight);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] HELPER: T_HelperBalloon missing"));
		}
		if (Atlas)
		{
			// Tail 15x16: top edge on the bottom border, tip reaching 8 px below it.
			Place(Speech, MakeAtlasImage(WidgetTree, Atlas, BalloonTailRect, FName(TEXT("HelperBalloonTail"))),
				14.f, HelperSpeechHeight - 8.f, 15.f, 16.f);
		}
		UTextBlock* SpeechText = MakeText(WidgetTree, FString(), PanelInk, 12, FName(TEXT("HelperSpeechText")));
		SpeechText->SetAutoWrapText(true);
		SpeechText->SetJustification(ETextJustify::Left);
		Place(Speech, SpeechText, 10.f, 15.f, 192.f, 370.f);   // #TEXTRECT 10 15 202 385 -> (10,15)-(202,385)
		HelperSpeechText = SpeechText;

		UButton* Close = WidgetTree->ConstructWidget<ULXJPanelButton>(ULXJPanelButton::StaticClass(),
			FName(TEXT("HelperSpeechClose")));
		if (Atlas)
		{
			Close->SetStyle(MakeAtlasButtonStyle(Atlas, ExitNormalRect, ExitOverRect, ExitPressRect));
		}
		Close->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnHelperSpeechClose);
		Place(Speech, Close, HelperSpeechWidth - 15.f, 2.f, 13.f, 13.f);
		HelperSpeechClose = Close;
	}
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), FName(TEXT("CreationDialogCanvas")));
	Canvas->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Box->AddChild(Canvas);
	if (Atlas)
	{
		Place(Canvas, MakeAtlasImage(WidgetTree, Atlas, FBox2D(FVector2D(253.f, 0.f), FVector2D(504.f, 389.f)),
			FName(TEXT("CreationDialogBack"))), 0.f, 0.f, 251.f, 389.f);
	}
	else
	{
		UBorder* FallbackBack = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), FName(TEXT("CreationDialogBack")));
		FallbackBack->SetBrushColor(PanelBack);
		FallbackBack->SetPadding(FMargin(0.f));
		FallbackBack->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		Place(Canvas, FallbackBack, 0.f, 0.f, 251.f, 389.f);
	}

	// LXJ-525: #CAPTIONRECT 0 0 251 19 + #MOVEABLE 1: transparent visible hit target over the caption;
	// the UUserWidget NativeOnMouse* handlers (end of this file) move the dialog slot while it is dragged.
	{
		UImage* DragHandle = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(),
			FName(TEXT("CreationDialogDrag")));
		DragHandle->SetBrush(FSlateColorBrush(FLinearColor::Transparent));
		DragHandle->SetVisibility(ESlateVisibility::Visible);
		Place(Canvas, DragHandle, 0.f, 0.f, 251.f, 19.f);
	}

	// Caption: the client's $STATIC at (15,3), #FONTIDX 2, white with a (1,1) black shadow.
	if (UTextBlock* Title = MakeText(WidgetTree, TEXT("创建角色"), PanelInk, 13, FName(TEXT("TitleText"))))
	{
		Title->SetJustification(ETextJustify::Left);
		Place(Canvas, Title, 15.f, 3.f, 220.f, 16.f);
	}

	// Name row: label 21,56; edit box 60,50 120x21; overlap-check button 185,52 56x19.
	// The client paints the edit box with atlas rect (852,195)-(972,216) and white text at x=10.
	// Name uniqueness is a creation service that does not exist yet, so that button is disabled, not a fake check.
	Place(Canvas, MakeText(WidgetTree, TEXT("名称"), PanelInk, 11, FName(TEXT("NameLabel"))), 21.f, 56.f, 40.f, 16.f);
	if (Atlas)
	{
		Place(Canvas, MakeAtlasImage(WidgetTree, Atlas, FBox2D(FVector2D(852.f, 195.f), FVector2D(972.f, 216.f)),
			FName(TEXT("NameBoxBack"))), 60.f, 50.f, 120.f, 21.f);
	}
	NameBox = WidgetTree->ConstructWidget<UEditableTextBox>(UEditableTextBox::StaticClass(), FName(TEXT("NameBox")));
	{
		// The atlas image is the background; the text box itself is transparent with white text at x=10.
		FEditableTextBoxStyle NameStyle = FEditableTextBoxStyle::GetDefault();
		const FSlateBrush Empty = FSlateColorBrush(FLinearColor::Transparent);
		NameStyle.SetBackgroundImageNormal(Empty);
		NameStyle.SetBackgroundImageHovered(Empty);
		NameStyle.SetBackgroundImageFocused(Empty);
		NameStyle.SetBackgroundImageReadOnly(Empty);
		NameStyle.SetForegroundColor(FSlateColor(PanelInk));
		NameStyle.SetFocusedForegroundColor(FSlateColor(PanelInk));
		NameStyle.SetPadding(FMargin(10.f, 0.f, 0.f, 0.f));
		NameStyle.TextStyle.Font.Size = 11;
		NameBox->SetWidgetStyle(NameStyle);
	}
	NameBox->SetText(FText::FromString(Name));
	NameBox->SetClearKeyboardFocusOnCommit(true);
	NameBox->OnTextChanged.AddDynamic(this, &ULXJCreationWidget::OnNameChanged);
	Place(Canvas, NameBox, 60.f, 50.f, 120.f, 21.f);

	if (UButton* Overlap = MakePanelButton(WidgetTree, Atlas, TEXT("检测"), 9, FName(TEXT("Button_OverlapCheck"))))
	{
		Overlap->SetIsEnabled(false);
		Place(Canvas, Overlap, 185.f, 52.f, 56.f, 19.f);
	}

	if (UTextBlock* Status = MakeText(WidgetTree, FString(), PanelGold, 10, FName(TEXT("StatusText"))))
	{
		Status->SetJustification(ETextJustify::Center);
		StatusText = Status;
		Place(Canvas, Status, 60.f, 76.f, 170.f, 16.f);
	}

	// Option rows, in the client's order: sex / hair / face / weapon. Coordinates are the script's own.
	// Not static: a function-local static keeps its old initial value after a Live Coding patch
	// (measured in LXJ-501: the row labels stayed 头发/脸/体格 while the inline literals updated).
	const TCHAR* RowLabelsText[4] = { TEXT("性别"), TEXT("发型"), TEXT("脸型"), TEXT("武器") };
	const float RowY[4] = { 110.f, 140.f, 170.f, 220.f };
	const float ArrowY[4] = { 108.f, 138.f, 167.f, 217.f };
	for (int32 Row = 0; Row < 4; ++Row)
	{
		UTextBlock* Label = MakeText(WidgetTree, RowLabelsText[Row], PanelInk, 11,
			FName(*FString::Printf(TEXT("RowLabel%d"), Row)));
		RowLabels.Add(Label);
		Place(Canvas, Label, 21.f, RowY[Row], 40.f, 16.f);

		if (Atlas)
		{
			// The client's value plate sits 5 px above the text: (91, RowY-5), 101x21, atlas (882,174)-(983,195).
			Place(Canvas, MakeAtlasImage(WidgetTree, Atlas, FBox2D(FVector2D(882.f, 174.f), FVector2D(983.f, 195.f)),
				FName(*FString::Printf(TEXT("ValueBack%d"), Row))), 91.f, RowY[Row] - 5.f, 101.f, 21.f);
		}

		UTextBlock* Value = MakeText(WidgetTree, TEXT("--"), PanelInk, 12,
			FName(*FString::Printf(TEXT("Value%d"), Row)));
		Value->SetJustification(ETextJustify::Center);
		ValueBlocks.Add(Value);
		Place(Canvas, Value, 91.f, RowY[Row], 100.f, 20.f);

		UButton* Left = MakeArrowButton(WidgetTree, Atlas, false,
			FName(*FString::Printf(TEXT("Button_Row%d_Left"), Row)));
		Place(Canvas, Left, 60.f, ArrowY[Row], 25.f, 15.f);
		UButton* Right = MakeArrowButton(WidgetTree, Atlas, true,
			FName(*FString::Printf(TEXT("Button_Row%d_Right"), Row)));
		Place(Canvas, Right, 200.f, ArrowY[Row], 25.f, 15.f);

		// Dynamic delegates need a literal member function pointer, so each row binds its own pair.
		switch (Row)
		{
		case 0:
			Left->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnSexLeft);
			Right->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnSexRight);
			break;
		case 1:
			Left->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnHairLeft);
			Right->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnHairRight);
			break;
		case 2:
			Left->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnFaceLeft);
			Right->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnFaceRight);
			break;
		default:
			Left->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnWeaponLeft);
			Right->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnWeaponRight);
			break;
		}
	}

	// Height and build: the client's GUAGEBAR 0..100 at (95, 275/305) 157x12, stored as 0..1.
	const TCHAR* GaugeLabels[2] = { TEXT("身高"), TEXT("体型") };
	const float GaugeY[2] = { 275.f, 305.f };
	for (int32 Gauge = 0; Gauge < 2; ++Gauge)
	{
		UTextBlock* Label = MakeText(WidgetTree, GaugeLabels[Gauge], PanelInk, 11,
			FName(*FString::Printf(TEXT("RowLabel%d"), 4 + Gauge)));
		RowLabels.Add(Label);
		Place(Canvas, Label, 21.f, GaugeY[Gauge], 40.f, 16.f);

		USlider* Bar = WidgetTree->ConstructWidget<USlider>(USlider::StaticClass(),
			FName(Gauge == 0 ? TEXT("HeightSlider") : TEXT("BuildSlider")));
		Bar->SetMinValue(0.f);
		Bar->SetMaxValue(1.f);
		Bar->SetStepSize(0.05f);
		Bar->SetValue(Gauge == 0 ? Height : Build);
		// LXJ-502: the client's GUAGEBAR track image (706,327)-(813,342) and its 12x12 knob
		// (816,330)-(828,342) from the same atlas; the old white/gold colour style is replaced.
		// The script also draws a static 107x15 copy of the track at (85,271); that copy is not drawn
		// here because the exact relation between that static and the 157x12 gauge is not verified.
		{
			FSliderStyle GaugeStyle = FSliderStyle::GetDefault();
			if (Atlas)
			{
				const FSlateBrush Track = MakeAtlasBrush(Atlas,
					FBox2D(FVector2D(706.f, 327.f), FVector2D(813.f, 342.f)));
				const FSlateBrush Knob = MakeAtlasBrush(Atlas,
					FBox2D(FVector2D(816.f, 330.f), FVector2D(828.f, 342.f)));
				GaugeStyle.SetNormalBarImage(Track);
				GaugeStyle.SetHoveredBarImage(Track);
				GaugeStyle.SetDisabledBarImage(Track);
				GaugeStyle.SetNormalThumbImage(Knob);
				GaugeStyle.SetHoveredThumbImage(Knob);
				GaugeStyle.SetDisabledThumbImage(Knob);
				GaugeStyle.SetBarThickness(12.f);
			}
			Bar->SetWidgetStyle(GaugeStyle);
		}
		// Mouse-only: a focused SSlider would swallow the arrow keys that Enhanced Input uses for the rows.
		Bar->IsFocusable = false;
		if (Gauge == 0)
		{
			HeightSlider = Bar;
		}
		else
		{
			BuildSlider = Bar;
		}
		Place(Canvas, Bar, 95.f, GaugeY[Gauge], 157.f, 12.f);
	}
	if (HeightSlider)
	{
		HeightSlider->OnValueChanged.AddDynamic(this, &ULXJCreationWidget::OnHeightChanged);
	}
	if (BuildSlider)
	{
		BuildSlider->OnValueChanged.AddDynamic(this, &ULXJCreationWidget::OnBuildChanged);
	}

	// Create 53,350 56x19; Cancel 143,350 56x19.
	if (UButton* Create = MakePanelButton(WidgetTree, Atlas, TEXT("创建"), 12, FName(TEXT("Button_Create"))))
	{
		Create->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnCreateClicked);
		Place(Canvas, Create, 53.f, 350.f, 56.f, 19.f);
	}
	if (UButton* Cancel = MakePanelButton(WidgetTree, Atlas, TEXT("取消"), 12, FName(TEXT("Button_Cancel"))))
	{
		Cancel->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnCancelClicked);
		Place(Canvas, Cancel, 143.f, 350.f, 56.f, 19.f);
	}

	// Build the rows first, then hand the tree to Slate.
	RefreshRows();
}

void ULXJCreationWidget::RefreshRows()
{
	if (ValueBlocks.Num() >= 4)
	{
		ValueBlocks[0]->SetText(OptionLabel(0, Sex));
		ValueBlocks[1]->SetText(OptionLabel(1, Hair));
		ValueBlocks[2]->SetText(OptionLabel(2, Face));
		ValueBlocks[3]->SetText(OptionLabel(3, Weapon));
	}

	// Keyboard cursor highlight: the selected row's label and value turn gold.
	for (int32 Index = 0; Index < RowLabels.Num(); ++Index)
	{
		if (RowLabels[Index])
		{
			RowLabels[Index]->SetColorAndOpacity(FSlateColor(Index == SelectedRow ? PanelGold : PanelInk));
		}
	}
	for (int32 Index = 0; Index < ValueBlocks.Num(); ++Index)
	{
		if (ValueBlocks[Index])
		{
			ValueBlocks[Index]->SetColorAndOpacity(FSlateColor(Index == SelectedRow ? PanelGold : PanelInk));
		}
	}

	// Push state into the interactive controls (without feeding their change events back into the state).
	if (NameBox && NameBox->GetText().ToString() != Name)
	{
		NameBox->SetText(FText::FromString(Name));
	}
	bSyncingControls = true;
	if (HeightSlider && !FMath::IsNearlyEqual(HeightSlider->GetValue(), Height))
	{
		HeightSlider->SetValue(Height);
	}
	if (BuildSlider && !FMath::IsNearlyEqual(BuildSlider->GetValue(), Build))
	{
		BuildSlider->SetValue(Build);
	}
	bSyncingControls = false;
}

// ---------------------------------------------------------------------------------------------------------
// Machine check (PIE): drives the real UMG controls' delegates and writes the result for the python wrapper.
// Kept out of the player path; it only reads/changes the creation panel state and resets it at the end.
// ---------------------------------------------------------------------------------------------------------
static void CreationRunCharMakePanelCheck(UWorld* World)
{
	FString Report;
	int32 Failures = 0;
	auto Check = [&Report, &Failures](bool bCondition, const FString& Message)
	{
		if (!bCondition)
		{
			++Failures;
			Report += FString::Printf(TEXT("FAIL %s\n"), *Message);
		}
	};

	ULXJCreationWidget* Panel = nullptr;
	if (World)
	{
		if (ALXJCharMakeController* Controller = Cast<ALXJCharMakeController>(World->GetFirstPlayerController()))
		{
			Panel = Controller->GetPanel();
		}
	}

	if (!Panel)
	{
		Check(false, TEXT("no CharMake controller/panel in the current world"));
	}
	else
	{
		auto Find = [Panel](const TCHAR* WidgetName) -> UWidget*
		{
			return Panel->GetWidgetFromName(FName(WidgetName));
		};
		auto FindButton = [&Find](const TCHAR* WidgetName) -> UButton*
		{
			return Cast<UButton>(Find(WidgetName));
		};

		const TCHAR* Required[] = {
			TEXT("NameBox"), TEXT("HeightSlider"), TEXT("BuildSlider"), TEXT("StatusText"),
			TEXT("LoginBarTop"), TEXT("LoginBarBottom"),
			TEXT("Button_Row0_Left"), TEXT("Button_Row0_Right"),
			TEXT("Button_Row1_Left"), TEXT("Button_Row1_Right"),
			TEXT("Button_Row2_Left"), TEXT("Button_Row2_Right"),
			TEXT("Button_Row3_Left"), TEXT("Button_Row3_Right"),
			TEXT("Button_Create"), TEXT("Button_Cancel"), TEXT("Button_OverlapCheck")
		};
		for (const TCHAR* WidgetName : Required)
		{
			Check(Find(WidgetName) != nullptr, FString::Printf(TEXT("missing control %s"), WidgetName));
		}

		// LXJ-588: CharMakeNewDlg #POINT y=0 + #OFFSET -15 90 + reference 07 place this 251x389 dialog at
		// the top-right (content top 90, right margin 15); lock the slot so a future refactor cannot return
		// to the old bottom-right guess (1,1)/(-15,-90).
		USizeBox* DialogBox = Cast<USizeBox>(Find(TEXT("CreationDialogSize")));
		Check(DialogBox != nullptr, TEXT("CreationDialogSize missing"));
		if (DialogBox)
		{
			Check(FMath::IsNearlyEqual(DialogBox->GetWidthOverride(), 251.f, 0.01f) &&
				FMath::IsNearlyEqual(DialogBox->GetHeightOverride(), 389.f, 0.01f),
				FString::Printf(TEXT("dialog size %.0fx%.0f != 251x389"),
					DialogBox->GetWidthOverride(), DialogBox->GetHeightOverride()));
			if (UCanvasPanelSlot* DialogSlot = Cast<UCanvasPanelSlot>(DialogBox->Slot))
			{
				const FAnchors DialogAnchors = DialogSlot->GetAnchors();
				Check(FMath::IsNearlyEqual(DialogAnchors.Minimum.X, 1.f, 0.001f) &&
					FMath::IsNearlyEqual(DialogAnchors.Minimum.Y, 0.f, 0.001f) &&
					FMath::IsNearlyEqual(DialogAnchors.Maximum.X, 1.f, 0.001f) &&
					FMath::IsNearlyEqual(DialogAnchors.Maximum.Y, 0.f, 0.001f),
					TEXT("dialog not anchored top-right"));
				Check(DialogSlot->GetAlignment().Equals(FVector2D(1.f, 0.f), 0.01f),
					TEXT("dialog alignment != (1,0)"));
				Check(DialogSlot->GetPosition().Equals(FVector2D(-15.f, 90.f), 0.01f),
					FString::Printf(TEXT("dialog position %s != (-15,90)"),
						*DialogSlot->GetPosition().ToString()));
				Check(DialogSlot->GetSize().Equals(FVector2D(251.f, 389.f), 0.01f),
					FString::Printf(TEXT("dialog slot size %s != (251,389)"),
						*DialogSlot->GetSize().ToString()));
			}
			else
			{
				Check(false, TEXT("dialog slot is not a canvas slot"));
			}
		}
		Report += TEXT("INFO dialog 251x389 anchor (1,0) pos (-15,90); ");

		const TCHAR* BoundButtons[] = {
			TEXT("Button_Row0_Left"), TEXT("Button_Row0_Right"),
			TEXT("Button_Row1_Left"), TEXT("Button_Row1_Right"),
			TEXT("Button_Row2_Left"), TEXT("Button_Row2_Right"),
			TEXT("Button_Row3_Left"), TEXT("Button_Row3_Right"),
			TEXT("Button_Create"), TEXT("Button_Cancel")
		};
		for (const TCHAR* WidgetName : BoundButtons)
		{
			UButton* Button = FindButton(WidgetName);
			Check(Button != nullptr && Button->OnClicked.IsBound(),
				FString::Printf(TEXT("%s has no click binding"), WidgetName));
		}
		UButton* Overlap = FindButton(TEXT("Button_OverlapCheck"));
		Check(Overlap != nullptr && !Overlap->GetIsEnabled(),
			TEXT("overlap check must stay a disabled placeholder"));

		// LXJ-543: fixed #BTNCLICKSOUND 55 on the 8 active arrows; the other three buttons carry no
		// sound field in CharMakeNewDlg and must stay silent.
		USoundBase* ArrowSound = LoadObject<USoundBase>(nullptr,
			TEXT("/Game/Replica/Audio/Loose/interface/in_ch_up.in_ch_up"));
		Check(ArrowSound != nullptr, TEXT("arrow click sound asset in_ch_up missing"));
		const TCHAR* ArrowButtons[] = {
			TEXT("Button_Row0_Left"), TEXT("Button_Row0_Right"),
			TEXT("Button_Row1_Left"), TEXT("Button_Row1_Right"),
			TEXT("Button_Row2_Left"), TEXT("Button_Row2_Right"),
			TEXT("Button_Row3_Left"), TEXT("Button_Row3_Right")
		};
		for (const TCHAR* WidgetName : ArrowButtons)
		{
			UButton* Arrow = FindButton(WidgetName);
			Check(Arrow != nullptr && Arrow->GetStyle().ClickedSlateSound.GetResourceObject() == ArrowSound,
				FString::Printf(TEXT("%s clicked sound != in_ch_up"), WidgetName));
		}
		const TCHAR* SilentButtons[] = {
			TEXT("Button_Create"), TEXT("Button_Cancel"), TEXT("Button_OverlapCheck")
		};
		for (const TCHAR* WidgetName : SilentButtons)
		{
			UButton* Silent = FindButton(WidgetName);
			Check(Silent != nullptr && Silent->GetStyle().ClickedSlateSound.GetResourceObject() == nullptr,
				FString::Printf(TEXT("%s should have no click sound"), WidgetName));
		}

		USlider* HeightSlider = Cast<USlider>(Find(TEXT("HeightSlider")));
		USlider* BuildSlider = Cast<USlider>(Find(TEXT("BuildSlider")));
		UEditableTextBox* NameBox = Cast<UEditableTextBox>(Find(TEXT("NameBox")));
		Check(HeightSlider && HeightSlider->OnValueChanged.IsBound(), TEXT("height slider has no value binding"));
		Check(BuildSlider && BuildSlider->OnValueChanged.IsBound(), TEXT("build slider has no value binding"));
		Check(NameBox && NameBox->OnTextChanged.IsBound(), TEXT("name box has no text binding"));

		const FName SexTags[2] = {
			FName(TEXT("CreationPreviewSexM")), FName(TEXT("CreationPreviewSexW"))
		};
		auto FindBaseActor = [World, &SexTags](int32 Sex) -> ASkeletalMeshActor*
		{
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				if (It->ActorHasTag(FName(TEXT("CreationPreviewBody"))) && It->ActorHasTag(SexTags[Sex]))
				{
					return *It;
				}
			}
			return nullptr;
		};
		auto FindBaseComponent = [&FindBaseActor](int32 Sex) -> USkeletalMeshComponent*
		{
			ASkeletalMeshActor* Base = FindBaseActor(Sex);
			return Base ? Base->GetSkeletalMeshComponent() : nullptr;
		};
		auto StanceName = [&FindBaseComponent](int32 Sex) -> FString
		{
			USkeletalMeshComponent* Base = FindBaseComponent(Sex);
			if (UAnimSingleNodeInstance* Node = Base ? Base->GetSingleNodeInstance() : nullptr)
			{
				if (UAnimationAsset* Asset = Node->GetAnimationAsset())
				{
					return Asset->GetName();
				}
			}
			return FString(TEXT("none"));
		};
		auto BaseFeetZ = [&FindBaseActor](int32 Sex) -> float
		{
			ASkeletalMeshActor* Base = FindBaseActor(Sex);
			USkeletalMeshComponent* Component = Base ? Base->GetSkeletalMeshComponent() : nullptr;
			if (!Component)
			{
				return 0.f;
			}
			// LXJ-513: body bounds only (the base actor also owns the static weapon components).
			const FBoxSphereBounds Bounds = Component->CalcBounds(Component->GetComponentTransform());
			return Bounds.Origin.Z - Bounds.BoxExtent.Z;
		};
		// Visible hair/face actor of the active sex: count, option index and mesh asset name.
		auto VisiblePart = [World](const TCHAR* Prefix, int32 Sex, int32& OutCount, int32& OutIndex,
			FString& OutMesh)
		{
			OutCount = 0;
			OutIndex = INDEX_NONE;
			OutMesh = TEXT("none");
			const FName SexTag(Sex == 0 ? TEXT("CreationPreviewSexM") : TEXT("CreationPreviewSexW"));
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				int32 Index = INDEX_NONE;
				for (const FName& Tag : It->Tags)
				{
					const FString Text = Tag.ToString();
					if (Text.StartsWith(Prefix))
					{
						Index = FCString::Atoi(*Text.Mid(FCString::Strlen(Prefix)));
					}
				}
				if (Index == INDEX_NONE || It->IsHidden())
				{
					continue;
				}
				++OutCount;
				OutIndex = Index;
				if (!It->ActorHasTag(SexTag))
				{
					OutMesh = TEXT("wrong-sex");
				}
				else if (USkeletalMeshComponent* Component = It->GetSkeletalMeshComponent())
				{
					if (USkeletalMesh* Mesh = Component->GetSkeletalMeshAsset())
					{
						OutMesh = Mesh->GetName();
					}
				}
			}
		};

		// Defaults after reset.
		Panel->ResetSelection();
		const FLXJCharacterDef Defaults = Panel->GetDefinition();
		Check(Defaults.Name.IsEmpty() && Defaults.Sex == 0 && Defaults.Hair == 0 && Defaults.Face == 0 &&
			Defaults.Weapon == 0 && FMath::IsNearlyEqual(Defaults.Height, 0.5f) &&
			FMath::IsNearlyEqual(Defaults.Build, 0.5f), TEXT("reset did not restore the defaults"));

		// LXJ-491: both sexes are spawned; only the selected sex's 17 parts are visible, and each sex
		// keeps its own stance, scale and feet.
		ASkeletalMeshActor* BaseActorM = FindBaseActor(0);
		ASkeletalMeshActor* BaseActorW = FindBaseActor(1);
		USkeletalMeshComponent* BaseComponentM = FindBaseComponent(0);
		USkeletalMeshComponent* BaseComponentW = FindBaseComponent(1);
		Check(BaseActorM != nullptr && BaseActorW != nullptr && BaseComponentM != nullptr &&
			BaseComponentW != nullptr, TEXT("both sex preview bases must be spawned"));
		if (BaseActorM && BaseActorW && BaseComponentM && BaseComponentW)
		{
			// LXJ-509/LXJ-513: weapon rows 0-5. Static rows are named static mesh components on each
			// sex base attached to the client's ShowWeapon bone; 拳 (row 1) is a Leader Pose follower
			// actor tagged CreationPreviewWeapon1. Only the active sex's selected row is visible.
			struct FWeaponExpect
			{
				const TCHAR* Name;
				const TCHAR* Mesh[2];
				const TCHAR* Bone;
				int32 Row;
			};
			static const FWeaponExpect WeaponExpect[] = {
				// LXJ-517: male sword is the bone-local mirrored SM_CreationWeaponSwordM; LXJ-520: female
				// sword is its own w11210 bone-local mirrored SM_CreationWeaponSwordW.
				{TEXT("CreationWeapon"), {TEXT("SM_CreationWeaponSwordM"), TEXT("SM_CreationWeaponSwordW")}, TEXT("Bone_R"), 0},
				{TEXT("CreationWeaponDo"), {TEXT("SM_CreationWeaponDoM"), TEXT("SM_CreationWeaponDoW")}, TEXT("Bone_R"), 2},
				{TEXT("CreationWeaponChang"), {TEXT("SM_CreationWeaponChangM"), TEXT("SM_CreationWeaponChangW")}, TEXT("Bone_R"), 3},
				{TEXT("CreationWeaponGung"), {TEXT("SM_CreationWeaponGungM"), TEXT("SM_CreationWeaponGungW")}, TEXT("Bone_L"), 4},
				{TEXT("CreationWeaponAmkiR"), {TEXT("SM_CreationWeaponAmkiRM"), TEXT("SM_CreationWeaponAmkiRW")}, TEXT("Bip01-R-Forearm"), 5},
				{TEXT("CreationWeaponAmkiL"), {TEXT("SM_CreationWeaponAmkiLM"), TEXT("SM_CreationWeaponAmkiLW")}, TEXT("Bip01-L-Forearm"), 5},
			};
			auto WeaponComp = [](ASkeletalMeshActor* Base, const TCHAR* Name) -> UStaticMeshComponent*
			{
				if (!Base)
				{
					return nullptr;
				}
				TArray<UStaticMeshComponent*> Components;
				Base->GetComponents<UStaticMeshComponent>(Components);
				for (UStaticMeshComponent* Component : Components)
				{
					if (Component && Component->GetFName() == FName(Name))
					{
						return Component;
					}
				}
				return nullptr;
			};
			auto KwonFollower = [World, &SexTags](int32 Sex) -> ASkeletalMeshActor*
			{
				for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
				{
					if (It->ActorHasTag(FName(TEXT("CreationPreviewWeapon1"))) &&
						It->ActorHasTag(SexTags[Sex]))
					{
						return *It;
					}
				}
				return nullptr;
			};
			UStaticMeshComponent* SwordM = WeaponComp(BaseActorM, TEXT("CreationWeapon"));
			UStaticMeshComponent* SwordW = WeaponComp(BaseActorW, TEXT("CreationWeapon"));
			const bool bSwordsPresent = SwordM != nullptr && SwordW != nullptr;
			Check(bSwordsPresent, TEXT("creation weapon component missing on a base actor"));
			int32 WeaponsAttached = 0;
			for (const FWeaponExpect& Exp : WeaponExpect)
			{
				for (int32 Side = 0; Side < 2; ++Side)
				{
					ASkeletalMeshActor* Base = Side == 0 ? BaseActorM : BaseActorW;
					USkeletalMeshComponent* BaseComp = Side == 0 ? BaseComponentM : BaseComponentW;
					UStaticMeshComponent* Comp = WeaponComp(Base, Exp.Name);
					if (!Comp)
					{
						Check(false, FString::Printf(TEXT("weapon component %s missing on sex %d base"), Exp.Name, Side));
						continue;
					}
					UStaticMesh* Mesh = Comp->GetStaticMesh();
					Check(Mesh != nullptr && Mesh->GetName() == Exp.Mesh[Side],
						FString::Printf(TEXT("weapon %s sex %d mesh %s, expected %s"), Exp.Name, Side,
							Mesh ? *Mesh->GetName() : TEXT("none"), Exp.Mesh[Side]));
					Check(Comp->GetAttachParent() == BaseComp && Comp->GetAttachSocketName() == FName(Exp.Bone),
						FString::Printf(TEXT("weapon %s sex %d attach %s/%s, expected base/%s"), Exp.Name, Side,
							Comp->GetAttachParent() ? *Comp->GetAttachParent()->GetName() : TEXT("none"),
							*Comp->GetAttachSocketName().ToString(), Exp.Bone));
					++WeaponsAttached;
				}
			}
			ASkeletalMeshActor* KwonM = KwonFollower(0);
			ASkeletalMeshActor* KwonW = KwonFollower(1);
			Check(KwonM != nullptr && KwonW != nullptr, TEXT("kwon leader pose follower missing for a sex"));
			for (int32 Side = 0; Side < 2; ++Side)
			{
				ASkeletalMeshActor* Follower = Side == 0 ? KwonM : KwonW;
				USkeletalMeshComponent* BaseComp = Side == 0 ? BaseComponentM : BaseComponentW;
				if (!Follower || !Follower->GetSkeletalMeshComponent())
				{
					continue;
				}
				USkeletalMeshComponent* Comp = Follower->GetSkeletalMeshComponent();
				USkeletalMesh* Mesh = Comp->GetSkeletalMeshAsset();
				const TCHAR* Expected = Side == 0 ? TEXT("SK_CreationWeaponKwonM") : TEXT("SK_CreationWeaponKwonW");
				Check(Mesh != nullptr && Mesh->GetName() == Expected,
					FString::Printf(TEXT("kwon follower sex %d mesh %s, expected %s"), Side,
						Mesh ? *Mesh->GetName() : TEXT("none"), Expected));
				Check(Comp->GetBaseComponent() == BaseComp,
					FString::Printf(TEXT("kwon follower sex %d leader pose is not the base"), Side));
			}
			auto WeaponRowVisible = [&](int32 ActiveSex, int32 ActiveWeapon, FString& OutWhy) -> bool
			{
				bool bOk = true;
				for (const FWeaponExpect& Exp : WeaponExpect)
				{
					UStaticMeshComponent* Comps[2] = {WeaponComp(BaseActorM, Exp.Name), WeaponComp(BaseActorW, Exp.Name)};
					for (int32 Side = 0; Side < 2; ++Side)
					{
						const bool bShould = Side == ActiveSex && Exp.Row == ActiveWeapon;
						const bool bIs = Comps[Side] && Comps[Side]->IsVisible();
						if (!Comps[Side] || bIs != bShould)
						{
							bOk = false;
							OutWhy += FString::Printf(TEXT("%s sex%d=%s(want %d); "), Exp.Name, Side,
								Comps[Side] ? (bIs ? TEXT("1") : TEXT("0")) : TEXT("missing"), bShould ? 1 : 0);
						}
					}
				}
				ASkeletalMeshActor* Followers[2] = {KwonM, KwonW};
				for (int32 Side = 0; Side < 2; ++Side)
				{
					const bool bShould = Side == ActiveSex && ActiveWeapon == 1;
					const bool bHidden = !Followers[Side] || Followers[Side]->IsHidden();
					if (!Followers[Side] || bHidden == bShould)
					{
						bOk = false;
						OutWhy += FString::Printf(TEXT("Kwon sex%d visible=%d(want %d); "), Side,
							bHidden ? 0 : 1, bShould ? 1 : 0);
					}
				}
				return bOk;
			};
			if (bSwordsPresent)
			{
				FString WeaponWhy;
				Check(WeaponRowVisible(0, 0, WeaponWhy),
					FString::Printf(TEXT("default weapon visibility: %s"), *WeaponWhy));
			}
			int32 PartCount = 0;
			int32 PartPosition = INDEX_NONE;
			FString PartMesh;
			Check(!BaseActorM->IsHidden() && BaseActorW->IsHidden(),
				TEXT("default sex 0 must show the male base and hide the female base"));
			Check(StanceName(0).Equals(TEXT("SK_CreationBasestand_gum")) &&
				StanceName(1).Equals(TEXT("SK_CreationBaseWstand_gum")),
				FString::Printf(TEXT("default stances are male %s / female %s"),
					*StanceName(0), *StanceName(1)));
			Check(BaseComponentM->GetRelativeScale3D().Equals(FVector(1.f), 0.001f) &&
				BaseComponentW->GetRelativeScale3D().Equals(FVector(1.f), 0.001f),
				TEXT("both sex bases must start at scale 1"));
			VisiblePart(TEXT("CreationPreviewHair"), 0, PartCount, PartPosition, PartMesh);
			Check(PartCount == 1 && PartPosition == 0 && PartMesh == TEXT("SK_CreationMHair01"),
				FString::Printf(TEXT("default male hair: count=%d index=%d mesh=%s"),
					PartCount, PartPosition, *PartMesh));
			VisiblePart(TEXT("CreationPreviewFace"), 0, PartCount, PartPosition, PartMesh);
			Check(PartCount == 1 && PartPosition == 0 && PartMesh == TEXT("SK_CreationMFace01"),
				FString::Printf(TEXT("default male face: count=%d index=%d mesh=%s"),
					PartCount, PartPosition, *PartMesh));

			// LXJ-513: every weapon row 0-5 on both sexes shows exactly one weapon (the right sex's
			// mesh on the right bone); SetSelection drives the same ApplyAppearance the buttons do.
			for (int32 Row = 0; Row < 6; ++Row)
			{
				Panel->SetSelection(0, 0, 0, static_cast<uint8>(Row));
				FString WeaponWhy;
				Check(Panel->GetDefinition().Weapon == Row && WeaponRowVisible(0, Row, WeaponWhy),
					FString::Printf(TEXT("male weapon row %d visibility: %s"), Row, *WeaponWhy));
			}
			for (int32 Row = 0; Row < 6; ++Row)
			{
				Panel->SetSelection(1, 0, 0, static_cast<uint8>(Row));
				FString WeaponWhy;
				Check(Panel->GetDefinition().Weapon == Row && WeaponRowVisible(1, Row, WeaponWhy),
					FString::Printf(TEXT("female weapon row %d visibility: %s"), Row, *WeaponWhy));
			}
			Panel->SetSelection(0, 0, 0, 0);
			Report += FString::Printf(TEXT("INFO weapons: static=%d/12 followers=%d/2 rows 0-5 both sexes\n"),
				WeaponsAttached, (KwonM ? 1 : 0) + (KwonW ? 1 : 0));

			// LXJ-493: horizontal rotation must turn the whole active-sex assembly, not only the base.
			if (APlayerController* RotationPC = World->GetFirstPlayerController())
			{
				if (ALXJCharMakePawn* RotationPawn = Cast<ALXJCharMakePawn>(RotationPC->GetPawn()))
				{
					// ResetSelection above makes the male base the visible one; tick the pawn once so
					// PreviewTarget is that base even if a previous PIE run left the other sex visible.
					RotationPawn->Tick(0.f);
					const float StartYaw = RotationPawn->GetCharacterYaw();
					RotationPawn->AddOrbitInput(FVector2D(40.f, 0.f));
					const float RotatedYaw = RotationPawn->GetCharacterYaw();
					int32 RotatedParts = 0;
					int32 OffYaw = 0;
					for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
					{
						if (!It->ActorHasTag(SexTags[0]))
						{
							continue;
						}
						++RotatedParts;
						if (FMath::Abs(FMath::FindDeltaAngleDegrees(It->GetActorRotation().Yaw, RotatedYaw)) > 0.5f)
						{
							++OffYaw;
						}
					}
					Check(RotatedParts == 18 && OffYaw == 0,
						FString::Printf(TEXT("rotation: target yaw %.1f, sex-0 parts %d, parts off yaw %d (expected 18: base + 8 hair + 8 face + kwon follower)"),
							RotatedYaw, RotatedParts, OffYaw));
					Check(FMath::Abs(FMath::FindDeltaAngleDegrees(BaseActorM->GetActorRotation().Yaw, RotatedYaw)) <= 0.5f,
						FString::Printf(TEXT("male base yaw %.1f, expected %.1f"),
							BaseActorM->GetActorRotation().Yaw, RotatedYaw));
					RotationPawn->AddOrbitInput(FVector2D(-40.f, 0.f));
					Check(FMath::Abs(FMath::FindDeltaAngleDegrees(RotationPawn->GetCharacterYaw(), StartYaw)) <= 0.01f &&
						FMath::Abs(FMath::FindDeltaAngleDegrees(BaseActorM->GetActorRotation().Yaw, StartYaw)) <= 0.5f,
						FString::Printf(TEXT("rotation reset: character %.2f -> %.2f base %.2f (start %.2f)"),
							StartYaw, RotationPawn->GetCharacterYaw(), BaseActorM->GetActorRotation().Yaw, StartYaw));
					UE_LOG(LogTemp, Log,
						TEXT("[LingXuJie] CHARMAKE: rotation whole assembly yaw %.1f, sex-0 parts %d, parts off yaw %d, reset character %.2f base %.1f"),
						RotatedYaw, RotatedParts, OffYaw, RotationPawn->GetCharacterYaw(),
						BaseActorM->GetActorRotation().Yaw);
					Report += FString::Printf(
						TEXT("INFO rotation: target yaw %.1f, sex-0 parts %d, parts off yaw %d, reset character %.2f base %.1f\n"),
						RotatedYaw, RotatedParts, OffYaw, RotationPawn->GetCharacterYaw(),
						BaseActorM->GetActorRotation().Yaw);
				}
				else
				{
					Check(false, TEXT("rotation check could not find ALXJCharMakePawn"));
				}
			}
			else
			{
				Check(false, TEXT("rotation check has no player controller"));
			}

			// Male hair options 6-8 now point at the HairList_M files m_hair_11/12/13 (LXJ-490).
			const TCHAR* MaleTailHairMeshes[3] = {
				TEXT("SK_CreationMHair11"), TEXT("SK_CreationMHair12"), TEXT("SK_CreationMHair13")
			};
			for (int32 Step = 0; Step < 5; ++Step)
			{
				if (UButton* HairRight = FindButton(TEXT("Button_Row1_Right")))
				{
					HairRight->OnClicked.Broadcast();
				}
			}
			for (int32 Index = 5; Index < 8; ++Index)
			{
				VisiblePart(TEXT("CreationPreviewHair"), 0, PartCount, PartPosition, PartMesh);
				Check(Panel->GetDefinition().Hair == Index && PartCount == 1 &&
					PartPosition == Index && PartMesh == MaleTailHairMeshes[Index - 5],
					FString::Printf(TEXT("male hair %d: def=%d count=%d index=%d mesh=%s expected %s"),
						Index, static_cast<int32>(Panel->GetDefinition().Hair), PartCount,
						PartPosition, *PartMesh, MaleTailHairMeshes[Index - 5]));
				if (Index < 7)
				{
					if (UButton* HairRight = FindButton(TEXT("Button_Row1_Right")))
					{
						HairRight->OnClicked.Broadcast();
					}
				}
			}

			// Real UMG sex row: 0 -> 1 resets hair/face and swaps the visible library.
			if (UButton* SexRight = FindButton(TEXT("Button_Row0_Right")))
			{
				SexRight->OnClicked.Broadcast();
			}
			const FLXJCharacterDef FemaleDef = Panel->GetDefinition();
			Check(FemaleDef.Sex == 1 && FemaleDef.Hair == 0 && FemaleDef.Face == 0,
				FString::Printf(TEXT("sex right -> sex=%d hair=%d face=%d, expected 1/0/0"),
					static_cast<int32>(FemaleDef.Sex), static_cast<int32>(FemaleDef.Hair),
					static_cast<int32>(FemaleDef.Face)));
			Check(BaseActorM->IsHidden() && !BaseActorW->IsHidden(),
				TEXT("sex 1 must hide the male base and show the female base"));
			if (bSwordsPresent)
			{
				FString WeaponWhy;
				Check(WeaponRowVisible(1, 0, WeaponWhy),
					FString::Printf(TEXT("sex 1 weapon visibility: %s"), *WeaponWhy));
			}
			Check(StanceName(1).Equals(TEXT("SK_CreationBaseWstand_gum")),
				FString::Printf(TEXT("female default stance is %s"), *StanceName(1)));
			VisiblePart(TEXT("CreationPreviewHair"), 1, PartCount, PartPosition, PartMesh);
			Check(PartCount == 1 && PartPosition == 0 && PartMesh == TEXT("SK_CreationWHair01"),
				FString::Printf(TEXT("female default hair: count=%d index=%d mesh=%s"),
					PartCount, PartPosition, *PartMesh));
			VisiblePart(TEXT("CreationPreviewFace"), 1, PartCount, PartPosition, PartMesh);
			Check(PartCount == 1 && PartPosition == 0 && PartMesh == TEXT("SK_CreationWFace01"),
				FString::Printf(TEXT("female default face: count=%d index=%d mesh=%s"),
					PartCount, PartPosition, *PartMesh));

			if (UButton* HairRight = FindButton(TEXT("Button_Row1_Right")))
			{
				HairRight->OnClicked.Broadcast();
			}
			VisiblePart(TEXT("CreationPreviewHair"), 1, PartCount, PartPosition, PartMesh);
			Check(Panel->GetDefinition().Hair == 1 && PartCount == 1 && PartPosition == 1 &&
				PartMesh == TEXT("SK_CreationWHair02"),
				FString::Printf(TEXT("female hair 1: def=%d count=%d index=%d mesh=%s"),
					static_cast<int32>(Panel->GetDefinition().Hair), PartCount, PartPosition, *PartMesh));
			if (UButton* FaceRight = FindButton(TEXT("Button_Row2_Right")))
			{
				FaceRight->OnClicked.Broadcast();
			}
			VisiblePart(TEXT("CreationPreviewFace"), 1, PartCount, PartPosition, PartMesh);
			Check(Panel->GetDefinition().Face == 1 && PartCount == 1 && PartPosition == 1 &&
				PartMesh == TEXT("SK_CreationWFace02"),
				FString::Printf(TEXT("female face 1: def=%d count=%d index=%d mesh=%s"),
					static_cast<int32>(Panel->GetDefinition().Face), PartCount, PartPosition, *PartMesh));

			for (int32 Step = 0; Step < 3; ++Step)
			{
				if (UButton* WeaponRight = FindButton(TEXT("Button_Row3_Right")))
				{
					WeaponRight->OnClicked.Broadcast();
				}
			}
			Check(Panel->GetDefinition().Weapon == 3,
				FString::Printf(TEXT("female weapon right x3 -> weapon %d, expected 3"),
					static_cast<int32>(Panel->GetDefinition().Weapon)));
			if (bSwordsPresent)
			{
				FString WeaponWhy;
				Check(WeaponRowVisible(1, 3, WeaponWhy),
					FString::Printf(TEXT("weapon 3 visibility: %s"), *WeaponWhy));
			}
			Check(StanceName(1).Equals(TEXT("SK_CreationBaseWstand_chang")) &&
				StanceName(0).Equals(TEXT("SK_CreationBasestand_chang")),
				FString::Printf(TEXT("weapon 3 stances are male %s / female %s"),
					*StanceName(0), *StanceName(1)));

			const float MaleFeetBefore = BaseFeetZ(0);
			const float FemaleFeetBefore = BaseFeetZ(1);
			if (HeightSlider)
			{
				HeightSlider->SetValue(0.25f);
			}
			if (BuildSlider)
			{
				BuildSlider->SetValue(0.75f);
			}
			const FVector FemaleScaled = BaseComponentW->GetRelativeScale3D();
			const FVector MaleScaled = BaseComponentM->GetRelativeScale3D();
			Check(FemaleScaled.Equals(FVector(1.05f, 0.95f, 1.05f), 0.001f) &&
				MaleScaled.Equals(FVector(1.05f, 0.95f, 1.05f), 0.001f),
				FString::Printf(TEXT("both sex scales are male %s / female %s"),
					*MaleScaled.ToString(), *FemaleScaled.ToString()));
			Check(FMath::Abs(BaseFeetZ(0) - MaleFeetBefore) <= 0.5f &&
				FMath::Abs(BaseFeetZ(1) - FemaleFeetBefore) <= 0.5f,
				FString::Printf(TEXT("feet moved: male %.2f female %.2f (expected <= 0.5)"),
					BaseFeetZ(0) - MaleFeetBefore, BaseFeetZ(1) - FemaleFeetBefore));
			int32 ScaledParts = 0;
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				bool bPart = It->ActorHasTag(FName(TEXT("CreationPreviewBody")));
				for (const FName& Tag : It->Tags)
				{
					const FString Text = Tag.ToString();
					if (Text.StartsWith(TEXT("CreationPreviewHair")) ||
						Text.StartsWith(TEXT("CreationPreviewFace")) ||
						Text.StartsWith(TEXT("CreationPreviewWeapon")))
					{
						bPart = true;
					}
				}
				if (bPart && It->GetSkeletalMeshComponent() &&
					FMath::IsNearlyEqual(It->GetSkeletalMeshComponent()->GetRelativeScale3D().Y, 0.95f, 0.001f))
				{
					++ScaledParts;
				}
			}
			Check(ScaledParts == 36,
				FString::Printf(TEXT("scaled part count=%d, expected 36 (2 bases + 16 hair + 16 face + 2 kwon followers)"),
					ScaledParts));

			if (UButton* CancelSex = FindButton(TEXT("Button_Cancel")))
			{
				CancelSex->OnClicked.Broadcast();
			}
			const FLXJCharacterDef AfterSexCancel = Panel->GetDefinition();
			Check(AfterSexCancel.Sex == 0 && AfterSexCancel.Hair == 0 && AfterSexCancel.Face == 0 &&
				AfterSexCancel.Weapon == 0 && FMath::IsNearlyEqual(AfterSexCancel.Height, 0.5f) &&
				FMath::IsNearlyEqual(AfterSexCancel.Build, 0.5f),
				TEXT("sex cancel did not restore defaults"));
			Check(!BaseActorM->IsHidden() && BaseActorW->IsHidden(),
				TEXT("sex cancel must show the male base and hide the female base"));
			if (bSwordsPresent)
			{
				FString WeaponWhy;
				Check(WeaponRowVisible(0, 0, WeaponWhy),
					FString::Printf(TEXT("cancel weapon visibility: %s"), *WeaponWhy));
				Report += FString::Printf(
					TEXT("INFO weapon: male socket %s parent %s mesh %s, cancel male=%d female=%d\n"),
					*SwordM->GetAttachSocketName().ToString(),
					SwordM->GetAttachParent() ? *SwordM->GetAttachParent()->GetName() : TEXT("none"),
					SwordM->GetStaticMesh() ? *SwordM->GetStaticMesh()->GetName() : TEXT("none"),
					SwordM->IsVisible(), SwordW->IsVisible());
			}
			Check(StanceName(0).Equals(TEXT("SK_CreationBasestand_gum")) &&
				StanceName(1).Equals(TEXT("SK_CreationBaseWstand_gum")),
				FString::Printf(TEXT("sex cancel stances are male %s / female %s"),
					*StanceName(0), *StanceName(1)));
			Check(BaseComponentM->GetRelativeScale3D().Equals(FVector(1.f), 0.001f) &&
				BaseComponentW->GetRelativeScale3D().Equals(FVector(1.f), 0.001f),
				TEXT("sex cancel did not restore both scales to 1"));
		}

		// Whitespace-only name must not commit (TryCommit returns false and does not travel).
		Panel->SetName(TEXT("   "));
		Check(!Panel->TryCommit(), TEXT("blank name was committed"));

		// Typing through the text box: surrounding whitespace is trimmed into the definition.
		if (NameBox)
		{
			NameBox->SetText(FText::FromString(TEXT("  少侠  ")));
		}
		const FLXJCharacterDef Named = Panel->GetDefinition();
		Check(Named.Name == TEXT("少侠") && Named.HasValidName(), TEXT("name box text did not round-trip trimmed"));

		// Real UGUI delegate: the hair row's right button moves the state and the preview visibility.
		if (UButton* HairRight = FindButton(TEXT("Button_Row1_Right")))
		{
			HairRight->OnClicked.Broadcast();
		}
		const int32 AfterHair = Panel->GetDefinition().Hair;
		Check(AfterHair == 1, FString::Printf(TEXT("hair right button produced hair %d, expected 1"), AfterHair));
		int32 VisibleHairCount = 0;
		int32 VisibleHairIndex = INDEX_NONE;
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			int32 Index = INDEX_NONE;
			for (const FName& Tag : It->Tags)
			{
				const FString Text = Tag.ToString();
				if (Text.StartsWith(TEXT("CreationPreviewHair")))
				{
					Index = FCString::Atoi(*Text.Mid(FCString::Strlen(TEXT("CreationPreviewHair"))));
				}
			}
			if (Index != INDEX_NONE && !It->IsHidden())
			{
				++VisibleHairCount;
				VisibleHairIndex = Index;
			}
		}
		Check(VisibleHairCount == 1 && VisibleHairIndex == AfterHair,
			FString::Printf(TEXT("preview visible hair count=%d index=%d, expected 1 x %d"),
				VisibleHairCount, VisibleHairIndex, AfterHair));

		// Face left from 0 wraps to 7 through the same delegate/state path.
		if (UButton* FaceLeft = FindButton(TEXT("Button_Row2_Left")))
		{
			FaceLeft->OnClicked.Broadcast();
		}
		Check(Panel->GetDefinition().Face == 7, TEXT("face left button did not wrap 0 -> 7"));

		// Sliders drive the same state.
		if (HeightSlider)
		{
			HeightSlider->SetValue(0.25f);
		}
		Check(FMath::IsNearlyEqual(Panel->GetDefinition().Height, 0.25f), TEXT("height slider did not update state"));
		if (BuildSlider)
		{
			BuildSlider->SetValue(0.75f);
		}
		Check(FMath::IsNearlyEqual(Panel->GetDefinition().Build, 0.75f), TEXT("build slider did not update state"));

		// Cancel through its button restores the defaults.
		if (UButton* Cancel = FindButton(TEXT("Button_Cancel")))
		{
			Cancel->OnClicked.Broadcast();
		}
		const FLXJCharacterDef AfterCancel = Panel->GetDefinition();
		Check(AfterCancel.Name.IsEmpty() && AfterCancel.Sex == 0 && AfterCancel.Hair == 0 &&
			AfterCancel.Face == 0 && AfterCancel.Weapon == 0 &&
			FMath::IsNearlyEqual(AfterCancel.Height, 0.5f) &&
			FMath::IsNearlyEqual(AfterCancel.Build, 0.5f), TEXT("cancel button did not restore the defaults"));

		// LXJ-489: the weapon row switches the base's stance; the two sliders scale every part and
		// keep the base's feet where they were.
		USkeletalMeshComponent* BaseComponent = FindBaseComponent(0);
		Check(BaseComponent != nullptr, TEXT("preview base body component missing"));
		if (BaseComponent)
		{
			Check(StanceName(0).EndsWith(TEXT("stand_gum")),
				FString::Printf(TEXT("default stance is %s, expected stand_gum"), *StanceName(0)));
			Check(BaseComponent->GetRelativeScale3D().Equals(FVector(1.f), 0.001f),
				FString::Printf(TEXT("default preview scale is %s, expected 1"),
					*BaseComponent->GetRelativeScale3D().ToString()));

			// Weapon right three times: 0 -> 3 (spear) and the base animation must switch to stand_chang.
			for (int32 Step = 0; Step < 3; ++Step)
			{
				if (UButton* WeaponRight = FindButton(TEXT("Button_Row3_Right")))
				{
					WeaponRight->OnClicked.Broadcast();
				}
			}
			Check(Panel->GetDefinition().Weapon == 3,
				FString::Printf(TEXT("weapon right x3 -> weapon %d, expected 3"),
					Panel->GetDefinition().Weapon));
			Check(StanceName(0).EndsWith(TEXT("stand_chang")),
				FString::Printf(TEXT("weapon 3 stance is %s, expected stand_chang"), *StanceName(0)));

			// Cancel back to defaults, then drive both sliders: (Build, Height, Build) = (1.05, 0.95, 1.05).
			if (UButton* Cancel2 = FindButton(TEXT("Button_Cancel")))
			{
				Cancel2->OnClicked.Broadcast();
			}
			const float FeetBeforeScale = BaseFeetZ(0);
			if (HeightSlider)
			{
				HeightSlider->SetValue(0.25f);
			}
			if (BuildSlider)
			{
				BuildSlider->SetValue(0.75f);
			}
			const FVector Scaled = BaseComponent->GetRelativeScale3D();
			Check(FMath::IsNearlyEqual(Scaled.X, 1.05f, 0.001f) &&
				FMath::IsNearlyEqual(Scaled.Y, 0.95f, 0.001f) &&
				FMath::IsNearlyEqual(Scaled.Z, 1.05f, 0.001f),
				FString::Printf(TEXT("preview scale at height .25/build .75 is %s, expected (1.050,0.950,1.050)"),
					*Scaled.ToString()));
			const float FeetAfterScale = BaseFeetZ(0);
			Check(FMath::Abs(FeetAfterScale - FeetBeforeScale) <= 0.5f,
				FString::Printf(TEXT("feet moved %.2f cm after scaling (expected <= 0.5)"),
					FeetAfterScale - FeetBeforeScale));
			int32 ScaledParts = 0;
			for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
			{
				bool bPart = It->ActorHasTag(FName(TEXT("CreationPreviewBody")));
				for (const FName& Tag : It->Tags)
				{
					const FString Text = Tag.ToString();
					if (Text.StartsWith(TEXT("CreationPreviewHair")) ||
						Text.StartsWith(TEXT("CreationPreviewFace")))
					{
						bPart = true;
					}
				}
				if (bPart && It->GetSkeletalMeshComponent() &&
					FMath::IsNearlyEqual(It->GetSkeletalMeshComponent()->GetRelativeScale3D().Y, 0.95f, 0.001f))
				{
					++ScaledParts;
				}
			}
			Check(ScaledParts == 34,
				FString::Printf(TEXT("scaled part count=%d, expected 34 (2 bases + 16 hair + 16 face)"), ScaledParts));

			if (UButton* Cancel3 = FindButton(TEXT("Button_Cancel")))
			{
				Cancel3->OnClicked.Broadcast();
			}
			Check(BaseComponent->GetRelativeScale3D().Equals(FVector(1.f), 0.001f),
				FString::Printf(TEXT("cancel did not restore scale (%s)"),
					*BaseComponent->GetRelativeScale3D().ToString()));
			Check(StanceName(0).EndsWith(TEXT("stand_gum")),
				FString::Printf(TEXT("cancel did not restore stance (%s)"), *StanceName(0)));
		}

		// Enhanced Input still receives keys in the GameAndUI mode. Send a Right key through
		// APlayerController::InputKey (the hardware-key entry point) and run the controller+pawn input
		// stack explicitly: this PIE runs while the owner's game window owns the OS foreground, so the
		// player tick was not a reliable place to observe the key (measured: IsInputKeyDown was false
		// 0.4 s later). Reset first: a Right on row 0 switches sex 0 -> 1, and the real Enhanced Input
		// mapping (key, modifiers, IA_Move -> OnMove -> StepChoice) must be what did it.
		Panel->ResetSelection();
		if (APlayerController* PC = World->GetFirstPlayerController())
		{
			if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport && PC->PlayerInput)
			{
				FSlateApplication::Get().SetAllUserFocusToGameViewport();
				// The keyboard is the primary input device (internal id 0); CreateFromInternalId is inline
				// and avoids adding the ApplicationCore module just for the mapper lookup.
				const FInputDeviceId Device = FInputDeviceId::CreateFromInternalId(0);
				TArray<UInputComponent*> Stack;
				if (PC->InputComponent)
				{
					Stack.Add(PC->InputComponent);
				}
				if (APawn* Pawn = PC->GetPawn())
				{
					if (Pawn->InputComponent)
					{
						Stack.Add(Pawn->InputComponent);
					}
				}
				PC->InputKey(FInputKeyEventArgs(GEngine->GameViewport->Viewport, Device, EKeys::Right, IE_Pressed, 0));
				PC->PlayerInput->ProcessInputStack(Stack, 0.016f, false);
				const FLXJCharacterDef AfterKey = Panel->GetDefinition();
				Check(AfterKey.Sex == 1,
					FString::Printf(TEXT("keyboard Right did not switch sex (sex=%d)"), AfterKey.Sex));
				Panel->ResetSelection();
				PC->InputKey(FInputKeyEventArgs(GEngine->GameViewport->Viewport, Device, EKeys::Right, IE_Released, 1));
				PC->PlayerInput->ProcessInputStack(Stack, 0.016f, false);
			}
			else
			{
				Check(false, TEXT("no game viewport/player input available for the keyboard check"));
			}
		}

		// LXJ-514: the left-side helper (香香) and its weapon speech balloon.
		Panel->ResetSelection();
		{
			UImage* HelperSpriteWidget = Cast<UImage>(Find(TEXT("HelperSprite")));
			UWidget* HelperSpeechWidget = Find(TEXT("HelperSpeech"));
			UButton* HelperClose = FindButton(TEXT("HelperSpeechClose"));
			UTextBlock* HelperNote = Cast<UTextBlock>(Find(TEXT("HelperSpeechText")));
			const bool bSpritePresent = HelperSpriteWidget != nullptr;
			Check(bSpritePresent, TEXT("helper sprite widget missing"));
			Check(HelperSpeechWidget != nullptr, TEXT("helper speech widget missing"));
			Check(HelperClose != nullptr && HelperClose->OnClicked.IsBound(),
				TEXT("helper speech close button missing or unbound"));
			Check(HelperNote != nullptr, TEXT("helper speech text widget missing"));
			if (bSpritePresent && HelperSpeechWidget)
			{
				UTexture2D* HelperTexture = Cast<UTexture2D>(HelperSpriteWidget->GetBrush().GetResourceObject());
				Check(HelperTexture != nullptr && HelperTexture->GetName() == TEXT("T_HelperSprite"),
					FString::Printf(TEXT("helper sprite texture is %s, expected T_HelperSprite"),
						HelperTexture ? *HelperTexture->GetName() : TEXT("none")));
				if (UCanvasPanelSlot* SpriteSlot = Cast<UCanvasPanelSlot>(HelperSpriteWidget->Slot))
				{
					Check(SpriteSlot->GetSize().Equals(FVector2D(60.f, 80.f), 0.01f) &&
						SpriteSlot->GetPosition().Equals(FVector2D(10.f, 116.f), 0.01f) &&
						SpriteSlot->GetAnchors().Minimum.Equals(FVector2D(0.f, 0.5f), 0.001f),
						FString::Printf(TEXT("helper sprite slot pos %s size %s anchor %s (expected 10,116 / 60x80 / anchor 0,0.5)"),
							*SpriteSlot->GetPosition().ToString(), *SpriteSlot->GetSize().ToString(),
							*SpriteSlot->GetAnchors().Minimum.ToString()));
				}
				if (UCanvasPanelSlot* SpeechSlot = Cast<UCanvasPanelSlot>(HelperSpeechWidget->Slot))
				{
					Check(SpeechSlot->GetSize().Equals(FVector2D(225.f, 391.f), 0.01f) &&
						SpeechSlot->GetPosition().Equals(FVector2D(10.f, -50.f), 0.01f) &&
						SpeechSlot->GetAnchors().Minimum.Equals(FVector2D(0.f, 0.5f), 0.001f),
						FString::Printf(TEXT("helper speech slot pos %s size %s anchor %s (expected 10,-50 / 225x391 / anchor 0,0.5)"),
							*SpeechSlot->GetPosition().ToString(), *SpeechSlot->GetSize().ToString(),
							*SpeechSlot->GetAnchors().Minimum.ToString()));
				}
				const bool bInitialHidden = Panel->GetHelperSpeechPage() == 0 &&
					HelperSpeechWidget->GetVisibility() == ESlateVisibility::Collapsed;
				Check(bInitialHidden, FString::Printf(TEXT("helper speech must start hidden (page=%d vis=%d)"),
					Panel->GetHelperSpeechPage(), static_cast<int32>(HelperSpeechWidget->GetVisibility())));

				// Weapon 0 -> 1 (拳, helper data 4): the speech opens on page 4.
				UButton* WeaponRight = FindButton(TEXT("Button_Row3_Right"));
				if (WeaponRight)
				{
					WeaponRight->OnClicked.Broadcast();
				}
				const int32 PageWeapon1 = Panel->GetHelperSpeechPage();
				Check(Panel->GetDefinition().Weapon == 1 && PageWeapon1 == 4 &&
					HelperSpeechWidget->GetVisibility() != ESlateVisibility::Collapsed,
					FString::Printf(TEXT("helper weapon 1 (拳): weapon=%d page=%d vis=%d, expected page 4 open"),
						Panel->GetDefinition().Weapon, PageWeapon1, static_cast<int32>(HelperSpeechWidget->GetVisibility())));
				// Further weapon changes while the list is not empty keep the open page (client IsListEmpty).
				if (WeaponRight)
				{
					WeaponRight->OnClicked.Broadcast();
					WeaponRight->OnClicked.Broadcast();
				}
				const int32 PageSticky = Panel->GetHelperSpeechPage();
				Check(Panel->GetDefinition().Weapon == 3 && PageSticky == 4,
					FString::Printf(TEXT("helper sticky page: weapon=%d page=%d, expected 3 / page 4 kept"),
						Panel->GetDefinition().Weapon, PageSticky));
				// Close button (HSI_EXITBTN) hides the balloon and empties the list.
				if (HelperClose)
				{
					HelperClose->OnClicked.Broadcast();
				}
				const bool bClosed = Panel->GetHelperSpeechPage() == 0 &&
					HelperSpeechWidget->GetVisibility() == ESlateVisibility::Collapsed;
				Check(bClosed, FString::Printf(TEXT("helper close button: page=%d vis=%d"),
					Panel->GetHelperSpeechPage(), static_cast<int32>(HelperSpeechWidget->GetVisibility())));
				// After closing, the next weapon change (3 -> 4 弓, helper data 6) opens page 6.
				if (WeaponRight)
				{
					WeaponRight->OnClicked.Broadcast();
				}
				const int32 PageAfterClose = Panel->GetHelperSpeechPage();
				Check(Panel->GetDefinition().Weapon == 4 && PageAfterClose == 6,
					FString::Printf(TEXT("helper weapon 4 (弓) after close: weapon=%d page=%d, expected page 6"),
						Panel->GetDefinition().Weapon, PageAfterClose));
				// Cancel / reset closes the balloon too.
				Panel->ResetSelection();
				const bool bResetClosed = Panel->GetHelperSpeechPage() == 0 &&
					HelperSpeechWidget->GetVisibility() == ESlateVisibility::Collapsed;
				Check(bResetClosed, FString::Printf(TEXT("helper reset: page=%d vis=%d"),
					Panel->GetHelperSpeechPage(), static_cast<int32>(HelperSpeechWidget->GetVisibility())));
				// Every weapon row 1..5 opens its own helper data page when the list is empty.
				int32 PagesOk = 0;
				for (int32 Row = 1; Row < 6; ++Row)
				{
					Panel->ResetSelection();
					Panel->SetSelection(0, 0, 0, static_cast<uint8>(Row));
					if (Panel->GetHelperSpeechPage() == WeaponHelperData[Row] &&
						HelperSpeechWidget->GetVisibility() != ESlateVisibility::Collapsed)
					{
						++PagesOk;
					}
					else
					{
						Check(false, FString::Printf(TEXT("helper weapon %d: page=%d expected %d"),
							Row, Panel->GetHelperSpeechPage(), WeaponHelperData[Row]));
					}
				}
				Check(HelperNote && HelperNote->GetText().IsEmpty(),
					TEXT("helper speech text must stay empty (Helper_Msg.bin blocked)"));
				Panel->ResetSelection();
				Report += FString::Printf(
					TEXT("INFO helper: sprite=%d initial_hidden=%d weapon1_page=%d sticky_page=%d closed=%d after_close_page=%d reset=%d pages=%d/5\n"),
					bSpritePresent ? 1 : 0, bInitialHidden ? 1 : 0, PageWeapon1, PageSticky,
					bClosed ? 1 : 0, PageAfterClose, bResetClosed ? 1 : 0, PagesOk);
			}
		}
	}

	const FString Path = FPaths::ProjectSavedDir() / TEXT("scratch/charmake_panel_check.txt");
	const FString Summary = FString::Printf(TEXT("CHARMAKE_PANEL: %s failures=%d\n%s"),
		Failures == 0 ? TEXT("PASS") : TEXT("FAIL"), Failures, *Report);
	FFileHelper::SaveStringToFile(Summary, *Path);
	FString Flat = Summary;
	Flat.ReplaceInline(TEXT("\n"), TEXT(" | "));
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] %s"), *Flat);
}

static FAutoConsoleCommandWithWorld GCharMakePanelCheckCommand(
	TEXT("LingXuJie.CharMakePanelCheck"),
	TEXT("Verify the character-creation UMG panel controls and state wiring in PIE (debug check)."),
	FConsoleCommandWithWorldDelegate::CreateStatic(&CreationRunCharMakePanelCheck));

// LXJ-493: machine-check/screenshot helper for the same rotation entry the mouse drag calls.
static void CreationRunCharMakeRotate(const TArray<FString>& Args, UWorld* World)
{
	if (!World || Args.Num() < 1)
	{
		return;
	}
	const float DeltaX = FCString::Atof(*Args[0]);
	if (APlayerController* PC = World->GetFirstPlayerController())
	{
		if (ALXJCharMakePawn* Pawn = Cast<ALXJCharMakePawn>(PC->GetPawn()))
		{
			Pawn->AddOrbitInput(FVector2D(DeltaX, 0.f));
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: debug rotate drag %.1f -> yaw %.1f"),
				DeltaX, Pawn->GetCharacterYaw());
		}
	}
}

static FAutoConsoleCommandWithWorldAndArgs GCharMakeRotateCommand(
	TEXT("LingXuJie.CharMakeRotate"),
	TEXT("Rotate the whole character-creation preview assembly by a horizontal drag delta (debug)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CreationRunCharMakeRotate));

// LXJ-494: debug-only Enter injection for the select-screen flow check. It goes through
// APlayerController::InputKey (the hardware-key entry point) and the select Tick's IsInputKeyDown,
// not a direct EnterWorld call. Released after 0.5 s so a rejected Enter does not stick.
static void CreationRunSelectEnterKey(UWorld* World)
{
	if (!World || !GEngine || !GEngine->GameViewport || !GEngine->GameViewport->Viewport)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] FLOW: select Enter injection unavailable"));
		return;
	}
	APlayerController* PC = World->GetFirstPlayerController();
	if (!PC || !PC->PlayerInput)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] FLOW: select Enter injection unavailable"));
		return;
	}
	FSlateApplication::Get().SetAllUserFocusToGameViewport();
	const FInputDeviceId Device = FInputDeviceId::CreateFromInternalId(0);
	TArray<UInputComponent*> Stack;
	if (PC->InputComponent)
	{
		Stack.Add(PC->InputComponent);
	}
	if (APawn* Pawn = PC->GetPawn())
	{
		if (Pawn->InputComponent)
		{
			Stack.Add(Pawn->InputComponent);
		}
	}
	PC->InputKey(FInputKeyEventArgs(GEngine->GameViewport->Viewport, Device, EKeys::Enter, IE_Pressed, 0));
	PC->PlayerInput->ProcessInputStack(Stack, 0.016f, false);
	TWeakObjectPtr<APlayerController> WeakPC = PC;
	FTimerHandle ReleaseHandle;
	World->GetTimerManager().SetTimer(ReleaseHandle, FTimerDelegate::CreateLambda([WeakPC, Device]()
	{
		APlayerController* LivePC = WeakPC.Get();
		if (!LivePC || !LivePC->PlayerInput || !GEngine || !GEngine->GameViewport || !GEngine->GameViewport->Viewport)
		{
			return;
		}
		TArray<UInputComponent*> ReleaseStack;
		if (LivePC->InputComponent)
		{
			ReleaseStack.Add(LivePC->InputComponent);
		}
		if (APawn* LivePawn = LivePC->GetPawn())
		{
			if (LivePawn->InputComponent)
			{
				ReleaseStack.Add(LivePawn->InputComponent);
			}
		}
		LivePC->InputKey(FInputKeyEventArgs(GEngine->GameViewport->Viewport, Device, EKeys::Enter, IE_Released, 1));
		LivePC->PlayerInput->ProcessInputStack(ReleaseStack, 0.016f, false);
	}), 0.5f, false);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] FLOW: select Enter key-down injected (0.5 s)"));
}

static FAutoConsoleCommandWithWorld GSelectEnterKeyCommand(
	TEXT("LingXuJie.SelectEnterKey"),
	TEXT("Inject a 0.5 s Enter key-down through the player controller for the select flow check (debug)."),
	FConsoleCommandWithWorldDelegate::CreateStatic(&CreationRunSelectEnterKey));

// LXJ-497: same hardware-key injection for Escape, so the select prompt's back-to-login path is
// checked through the GameMode's real IsInputKeyDown edge, not by calling BeginLogin from a test.
static void CreationRunSelectEscapeKey(UWorld* World)
{
	if (!World || !GEngine || !GEngine->GameViewport || !GEngine->GameViewport->Viewport)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] FLOW: select Escape injection unavailable"));
		return;
	}
	APlayerController* PC = World->GetFirstPlayerController();
	if (!PC || !PC->PlayerInput)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] FLOW: select Escape injection unavailable"));
		return;
	}
	FSlateApplication::Get().SetAllUserFocusToGameViewport();
	const FInputDeviceId Device = FInputDeviceId::CreateFromInternalId(0);
	TArray<UInputComponent*> Stack;
	if (PC->InputComponent)
	{
		Stack.Add(PC->InputComponent);
	}
	if (APawn* Pawn = PC->GetPawn())
	{
		if (Pawn->InputComponent)
		{
			Stack.Add(Pawn->InputComponent);
		}
	}
	PC->InputKey(FInputKeyEventArgs(GEngine->GameViewport->Viewport, Device, EKeys::Escape, IE_Pressed, 0));
	PC->PlayerInput->ProcessInputStack(Stack, 0.016f, false);
	TWeakObjectPtr<APlayerController> WeakPC = PC;
	FTimerHandle ReleaseHandle;
	World->GetTimerManager().SetTimer(ReleaseHandle, FTimerDelegate::CreateLambda([WeakPC, Device]()
	{
		APlayerController* LivePC = WeakPC.Get();
		if (!LivePC || !LivePC->PlayerInput || !GEngine || !GEngine->GameViewport || !GEngine->GameViewport->Viewport)
		{
			return;
		}
		TArray<UInputComponent*> ReleaseStack;
		if (LivePC->InputComponent)
		{
			ReleaseStack.Add(LivePC->InputComponent);
		}
		if (APawn* LivePawn = LivePC->GetPawn())
		{
			if (LivePawn->InputComponent)
			{
				ReleaseStack.Add(LivePawn->InputComponent);
			}
		}
		LivePC->InputKey(FInputKeyEventArgs(GEngine->GameViewport->Viewport, Device, EKeys::Escape, IE_Released, 1));
		LivePC->PlayerInput->ProcessInputStack(ReleaseStack, 0.016f, false);
	}), 0.5f, false);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] FLOW: select Escape key-down injected (0.5 s)"));
}

static FAutoConsoleCommandWithWorld GSelectEscapeKeyCommand(
	TEXT("LingXuJie.SelectEscapeKey"),
	TEXT("Inject a 0.5 s Escape key-down through the player controller for the select back check (debug)."),
	FConsoleCommandWithWorldDelegate::CreateStatic(&CreationRunSelectEscapeKey));

// LXJ-495 spike: can the world player show a creation-part assembly while the original SK_Man stays the
// pose leader? Debug-only; do not wire this into ApplyCreationDef until the PIE evidence is in.
namespace
{
	const TCHAR* GWorldAppearanceSpikeTag = TEXT("WorldAppearanceSpike");
	TWeakObjectPtr<USkeletalMeshComponent> GWorldSpikeLeader;
	EVisibilityBasedAnimTickOption GWorldSpikeOriginalTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	bool GWorldSpikeLeaderWasVisible = true;
	bool GWorldSpikeLeaderCastShadow = true;
	bool GWorldSpikeActive = false;

	FString WorldSpikeBasePath(int32 Sex)
	{
		return Sex == 0
			? TEXT("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/SK_CreationBase.SK_CreationBase")
			: TEXT("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/SkeletalMeshes/SK_CreationBaseW.SK_CreationBaseW");
	}

	FString WorldSpikeHairPath(int32 Sex, int32 Index)
	{
		const TCHAR* Root = Sex == 0
			? TEXT("/Game/Moxiang/Skeletal/CreationParts")
			: TEXT("/Game/Moxiang/Skeletal/CreationPartsW");
		const TCHAR* Prefix = Sex == 0 ? TEXT("m_hair") : TEXT("w_hair");
		const TCHAR* MeshPrefix = Sex == 0 ? TEXT("SK_CreationMHair") : TEXT("SK_CreationWHair");
		const int32 Number = Index < 5 ? Index + 1 : Index + 6;
		const FString Folder = Index < 5
			? FString::Printf(TEXT("%s%02d"), Prefix, Number)
			: FString::Printf(TEXT("%s_%02d"), Prefix, Number);
		return FString::Printf(TEXT("%s/%s/%s/SkeletalMeshes/%s%02d.%s%02d"),
			Root, *Folder, *Folder, MeshPrefix, Number, MeshPrefix, Number);
	}

	FString WorldSpikeFacePath(int32 Sex, int32 Index)
	{
		const TCHAR* Root = Sex == 0
			? TEXT("/Game/Moxiang/Skeletal/CreationParts")
			: TEXT("/Game/Moxiang/Skeletal/CreationPartsW");
		const TCHAR* Prefix = Sex == 0 ? TEXT("m_face") : TEXT("w_face");
		const TCHAR* MeshPrefix = Sex == 0 ? TEXT("SK_CreationMFace") : TEXT("SK_CreationWFace");
		const int32 Number = Index + 1;
		const FString Folder = FString::Printf(TEXT("%s%02d"), Prefix, Number);
		return FString::Printf(TEXT("%s/%s/%s/SkeletalMeshes/%s%02d.%s%02d"),
			Root, *Folder, *Folder, MeshPrefix, Number, MeshPrefix, Number);
	}

	ASkeletalMeshActor* SpawnWorldSpikeFollower(UWorld* World, USkeletalMeshComponent* Leader,
		const FString& MeshPath, const TCHAR* PartTag)
	{
		USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *MeshPath);
		if (!Mesh)
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] WORLD-APPEARANCE: missing mesh %s"), *MeshPath);
			return nullptr;
		}
		const FTransform LeaderTransform = Leader->GetComponentTransform();
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ASkeletalMeshActor* Actor = World->SpawnActor<ASkeletalMeshActor>(
			ASkeletalMeshActor::StaticClass(), LeaderTransform, Params);
		if (!Actor)
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] WORLD-APPEARANCE: spawn failed %s"), *MeshPath);
			return nullptr;
		}
		USkeletalMeshComponent* Component = Actor->GetSkeletalMeshComponent();
		if (!Component)
		{
			Actor->Destroy();
			return nullptr;
		}
		Component->SetSkeletalMeshAsset(Mesh);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Actor->AttachToComponent(Leader, FAttachmentTransformRules::KeepWorldTransform);
		Component->SetLeaderPoseComponent(Leader, true);
		Actor->Tags.Add(FName(GWorldAppearanceSpikeTag));
		if (PartTag)
		{
			Actor->Tags.Add(FName(PartTag));
		}
		return Actor;
	}

	void DestroyWorldSpikeFollowers(UWorld* World)
	{
		TArray<AActor*> ToDestroy;
		for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(FName(GWorldAppearanceSpikeTag)))
			{
				ToDestroy.Add(*It);
			}
		}
		for (AActor* Actor : ToDestroy)
		{
			if (Actor)
			{
				Actor->Destroy();
			}
		}
	}
}

static void CreationRunWorldAppearanceSpike(const TArray<FString>& Args, UWorld* World)
{
	if (!World)
	{
		return;
	}
	int32 Sex = 1;
	int32 Hair = 0;
	int32 Face = 0;
	if (Args.Num() >= 3)
	{
		Sex = FMath::Clamp(FCString::Atoi(*Args[0]), 0, 1);
		Hair = FMath::Clamp(FCString::Atoi(*Args[1]), 0, 7);
		Face = FMath::Clamp(FCString::Atoi(*Args[2]), 0, 7);
	}
	APlayerController* PC = World->GetFirstPlayerController();
	ALXJCharacter* Character = PC ? Cast<ALXJCharacter>(PC->GetPawn()) : nullptr;
	USkeletalMeshComponent* Leader = Character ? Character->GetMesh() : nullptr;
	if (!Leader)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] WORLD-APPEARANCE: no player character/mesh"));
		return;
	}
	if (GWorldSpikeActive)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] WORLD-APPEARANCE: spike already active; run WorldAppearanceReset first"));
		return;
	}
	if (!Leader->IsVisible())
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] WORLD-APPEARANCE: player mesh is already hidden; not stacking a spike"));
		return;
	}
	ASkeletalMeshActor* BaseFollower = SpawnWorldSpikeFollower(World, Leader, WorldSpikeBasePath(Sex), TEXT("WorldAppearanceSpikeBase"));
	ASkeletalMeshActor* HairFollower = SpawnWorldSpikeFollower(World, Leader, WorldSpikeHairPath(Sex, Hair), TEXT("WorldAppearanceSpikeHair"));
	ASkeletalMeshActor* FaceFollower = SpawnWorldSpikeFollower(World, Leader, WorldSpikeFacePath(Sex, Face), TEXT("WorldAppearanceSpikeFace"));
	if (!BaseFollower)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] WORLD-APPEARANCE: base follower missing; aborting without hiding the player"));
		DestroyWorldSpikeFollowers(World);
		return;
	}
	GWorldSpikeLeader = Leader;
	GWorldSpikeOriginalTickOption = Leader->VisibilityBasedAnimTickOption;
	GWorldSpikeLeaderWasVisible = Leader->IsVisible();
	GWorldSpikeLeaderCastShadow = Leader->CastShadow;
	Leader->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Leader->SetCastShadow(false);
	Leader->SetVisibility(false, false);
	GWorldSpikeActive = true;
	UE_LOG(LogTemp, Log,
		TEXT("[LingXuJie] WORLD-APPEARANCE: spike sex=%d hair=%d face=%d base=%s hair=%s face=%s followers=%d leaderScale=(%.3f,%.3f,%.3f) hidden=%d"),
		Sex, Hair, Face, BaseFollower ? TEXT("ok") : TEXT("missing"),
		HairFollower ? TEXT("ok") : TEXT("missing"), FaceFollower ? TEXT("ok") : TEXT("missing"),
		(BaseFollower ? 1 : 0) + (HairFollower ? 1 : 0) + (FaceFollower ? 1 : 0),
		Leader->GetComponentScale().X, Leader->GetComponentScale().Y, Leader->GetComponentScale().Z,
		Leader->IsVisible() ? 0 : 1);
}

static FAutoConsoleCommandWithWorldAndArgs GWorldAppearanceSpikeCommand(
	TEXT("LingXuJie.WorldAppearanceSpike"),
	TEXT("Spike: hide the player mesh and show creation base/hair/face followers through leader pose (debug)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CreationRunWorldAppearanceSpike));

static void CreationRunWorldAppearanceReset(UWorld* World)
{
	if (!World)
	{
		return;
	}
	DestroyWorldSpikeFollowers(World);
	USkeletalMeshComponent* Leader = GWorldSpikeLeader.Get();
	if (Leader)
	{
		Leader->SetVisibility(GWorldSpikeLeaderWasVisible, false);
		Leader->SetCastShadow(GWorldSpikeLeaderCastShadow);
		Leader->VisibilityBasedAnimTickOption = GWorldSpikeOriginalTickOption;
	}
	GWorldSpikeLeader.Reset();
	GWorldSpikeActive = false;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] WORLD-APPEARANCE: reset (leader restored=%d)"), Leader != nullptr);
}

static FAutoConsoleCommandWithWorld GWorldAppearanceResetCommand(
	TEXT("LingXuJie.WorldAppearanceReset"),
	TEXT("Reset the world appearance spike: show the original player mesh and destroy the spike followers (debug)."),
	FConsoleCommandWithWorldDelegate::CreateStatic(&CreationRunWorldAppearanceReset));

// LXJ-496 pilot: spawn one custom base follower (for a re-indexed female base on the player rig) so the
// leader-pose deformation can be compared with the standard female library. Debug-only.
static void CreationRunWorldAppearanceSpikeBase(const TArray<FString>& Args, UWorld* World)
{
	if (!World || Args.Num() < 1)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] WORLD-APPEARANCE: base spike needs a mesh path"));
		return;
	}
	APlayerController* PC = World->GetFirstPlayerController();
	ALXJCharacter* Character = PC ? Cast<ALXJCharacter>(PC->GetPawn()) : nullptr;
	USkeletalMeshComponent* Leader = Character ? Character->GetMesh() : nullptr;
	if (!Leader)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] WORLD-APPEARANCE: base spike has no player character/mesh"));
		return;
	}
	if (GWorldSpikeActive)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] WORLD-APPEARANCE: spike already active; run WorldAppearanceReset first"));
		return;
	}
	if (!Leader->IsVisible())
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] WORLD-APPEARANCE: player mesh is already hidden; not stacking a spike"));
		return;
	}
	const FString MeshPath = Args[0];
	ASkeletalMeshActor* BaseFollower = SpawnWorldSpikeFollower(World, Leader, MeshPath, TEXT("WorldAppearanceSpikeBase"));
	if (!BaseFollower)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] WORLD-APPEARANCE: base spike mesh failed (%s)"), *MeshPath);
		DestroyWorldSpikeFollowers(World);
		return;
	}
	GWorldSpikeLeader = Leader;
	GWorldSpikeOriginalTickOption = Leader->VisibilityBasedAnimTickOption;
	GWorldSpikeLeaderWasVisible = Leader->IsVisible();
	GWorldSpikeLeaderCastShadow = Leader->CastShadow;
	Leader->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Leader->SetCastShadow(false);
	Leader->SetVisibility(false, false);
	GWorldSpikeActive = true;
	UE_LOG(LogTemp, Log,
		TEXT("[LingXuJie] WORLD-APPEARANCE: base spike mesh=%s base=ok followers=1 leaderScale=(%.3f,%.3f,%.3f) hidden=1"),
		*MeshPath, Leader->GetComponentScale().X, Leader->GetComponentScale().Y, Leader->GetComponentScale().Z);
}

static FAutoConsoleCommandWithWorldAndArgs GWorldAppearanceSpikeBaseCommand(
	TEXT("LingXuJie.WorldAppearanceSpikeBase"),
	TEXT("Spike: hide the player mesh and show one custom creation base follower through leader pose (debug)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CreationRunWorldAppearanceSpikeBase));

FReply ULXJCreationWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (!bDialogDragging && InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton &&
		LXJDialogDrag::IsUnderHandle(this, TEXT("CreationDialogDrag"), InMouseEvent))
	{
		if (UCanvasPanelSlot* DialogSlot = LXJDialogDrag::DialogSlot(this, TEXT("CreationDialogSize")))
		{
			bDialogDragging = true;
			DialogDragStartMouse = LXJDialogDrag::MouseLocal(InGeometry, InMouseEvent);
			DialogDragStartPosition = DialogSlot->GetPosition();
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: panel drag start pos=(%.1f,%.1f)"),
				DialogDragStartPosition.X, DialogDragStartPosition.Y);
			return FReply::Handled().CaptureMouse(TakeWidget());
		}
	}
	return Super::NativeOnMouseButtonDown(InGeometry, InMouseEvent);
}

FReply ULXJCreationWidget::NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (bDialogDragging)
	{
		if (UCanvasPanelSlot* DialogSlot = LXJDialogDrag::DialogSlot(this, TEXT("CreationDialogSize")))
		{
			const FVector2D Local = LXJDialogDrag::MouseLocal(InGeometry, InMouseEvent);
			const FVector2D Desired = DialogDragStartPosition + (Local - DialogDragStartMouse);
			DialogSlot->SetPosition(LXJDialogDrag::ClampPosition(InGeometry, DialogSlot, Desired));
		}
		return FReply::Handled();
	}
	return Super::NativeOnMouseMove(InGeometry, InMouseEvent);
}

FReply ULXJCreationWidget::NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (bDialogDragging && InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		bDialogDragging = false;
		if (UCanvasPanelSlot* DialogSlot = LXJDialogDrag::DialogSlot(this, TEXT("CreationDialogSize")))
		{
			const FVector2D Position = DialogSlot->GetPosition();
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: panel drag end pos=(%.1f,%.1f)"),
				Position.X, Position.Y);
		}
		return FReply::Handled().ReleaseMouseCapture();
	}
	return Super::NativeOnMouseButtonUp(InGeometry, InMouseEvent);
}
