#include "LXJLoginWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/CheckBox.h"
#include "Components/EditableTextBox.h"
#include "Components/Image.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "HAL/IConsoleManager.h"
#include "LXJCreationWidget.h"
#include "LXJDialogDrag.h"
#include "LXJFlowSubsystem.h"
#include "LXJFrontEndModes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Styling/SlateTypes.h"
#include "Sound/SlateSound.h"
#include "Sound/SoundBase.h"

namespace
{
	const FLinearColor LoginWidgetBack(0.03f, 0.04f, 0.06f, 0.86f);
	const FLinearColor LoginWidgetDim(0.55f, 0.60f, 0.70f, 0.60f);

	// LXJ-555: the live official 2026 client's login dialog Image/InterfaceScript/IDDlg_N3.bin,
	// decoded by Tools/prepare_login_ui_n3.py into Assets/UI/login_ui/login_ui_layout.json.
	// Page 0 of the atlas is /Game/UI/CharMake/T_CharMakeAtlas (Image/2D/1.tif, 1024x1024, alpha in
	// the 4th channel).  The earlier fixed-CN2025 IDDlg.bin (197x150, labels y42/74) is history.
	constexpr float LoginWidgetAtlasSize = 1024.f;
	const FBox2D LoginWidgetDialogPlateRect(FVector2D(702.f, 0.f), FVector2D(898.f, 150.f));
	const FBox2D LoginWidgetEditBoxRect(FVector2D(852.f, 195.f), FVector2D(972.f, 216.f));
	const FBox2D LoginWidgetButtonNormal(FVector2D(791.f, 152.f), FVector2D(847.f, 171.f));
	const FBox2D LoginWidgetButtonOver(FVector2D(791.f, 171.f), FVector2D(847.f, 190.f));
	const FBox2D LoginWidgetButtonPress(FVector2D(791.f, 191.f), FVector2D(847.f, 209.f));
	// IDDlg_N3 top buttons MT_BTN_SITE / MT_BTN_REGIST: 70x21, normal/over (700,692)-(770,713),
	// press (700,734)-(770,755); texts 1198 游戏官网 / 1199 账号注册, #BTNTEXT 225,225,225.
	const FBox2D LoginWidgetTopButtonNormal(FVector2D(700.f, 692.f), FVector2D(770.f, 713.f));
	const FBox2D LoginWidgetTopButtonPress(FVector2D(700.f, 734.f), FVector2D(770.f, 755.f));
	// T_LoginCheckbox is an 18x36 strip (top 18 rows = unchecked cell, bottom 18 = checked cell),
	// cut from fixed CN2025 Image/2D/6.tif (page 201) cells (751,0)-(769,36).
	const FBox2D LoginWidgetCheckboxUnchecked(FVector2D(0.f, 0.f), FVector2D(18.f, 18.f));
	const FBox2D LoginWidgetCheckboxChecked(FVector2D(0.f, 18.f), FVector2D(18.f, 36.f));
	// #FGCOLOR / #TEXTCOLOR / #BTNTEXT: 255,255,255 for text and 225,225,225 for button captions.
	const FLinearColor LoginWidgetScriptInk(225.f / 255.f, 225.f / 255.f, 225.f / 255.f, 1.f);
	const FLinearColor LoginWidgetScriptWhite(1.f, 1.f, 1.f, 1.f);

	FSlateBrush LoginWidgetMakeAtlasBrush(UTexture2D* Atlas, const FBox2D& Rect)
	{
		FSlateBrush Brush;
		Brush.SetResourceObject(Atlas);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.ImageSize = FVector2D(Rect.GetSize());
		Brush.SetUVRegion(FBox2D(FVector2D(Rect.Min.X / LoginWidgetAtlasSize, Rect.Min.Y / LoginWidgetAtlasSize),
			FVector2D(Rect.Max.X / LoginWidgetAtlasSize, Rect.Max.Y / LoginWidgetAtlasSize)));
		return Brush;
	}

	// LXJ-555: region brush for a small non-atlas texture (T_LoginCheckbox 18x36 strip).
	FSlateBrush LoginWidgetMakeRegionBrush(UTexture2D* Texture, float TextureWidth, float TextureHeight,
		const FBox2D& Rect)
	{
		FSlateBrush Brush;
		Brush.SetResourceObject(Texture);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.ImageSize = FVector2D(Rect.GetSize());
		Brush.SetUVRegion(FBox2D(FVector2D(Rect.Min.X / TextureWidth, Rect.Min.Y / TextureHeight),
			FVector2D(Rect.Max.X / TextureWidth, Rect.Max.Y / TextureHeight)));
		return Brush;
	}

	// LXJ-555: whole-texture UImage (login bars 1024x128, 16+ badge 94x119) - same as LXJ-506.
	UImage* LoginWidgetMakeFullTextureImage(UWidgetTree* Tree, UTexture2D* Texture, FName WidgetName,
		const FVector2D& ImageSize)
	{
		UImage* Image = Tree->ConstructWidget<UImage>(UImage::StaticClass(), WidgetName);
		FSlateBrush Brush;
		Brush.SetResourceObject(Texture);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.ImageSize = ImageSize;
		Image->SetBrush(Brush);
		Image->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Image;
	}

	// LXJ-555: IDDlg_N3 top button style (atlas rects 700,692..770,713 / press 700,734..770,755).
	FButtonStyle LoginWidgetMakeTopButtonStyle(UTexture2D* Atlas)
	{
		FButtonStyle Style = FButtonStyle::GetDefault();
		if (Atlas)
		{
			Style.SetNormal(LoginWidgetMakeAtlasBrush(Atlas, LoginWidgetTopButtonNormal));
			Style.SetHovered(LoginWidgetMakeAtlasBrush(Atlas, LoginWidgetTopButtonNormal));
			Style.SetPressed(LoginWidgetMakeAtlasBrush(Atlas, LoginWidgetTopButtonPress));
			Style.SetDisabled(LoginWidgetMakeAtlasBrush(Atlas, LoginWidgetTopButtonNormal));
		}
		Style.SetDisabledForeground(FSlateColor(LoginWidgetDim));
		return Style;
	}

	UImage* LoginWidgetMakeAtlasImage(UWidgetTree* Tree, UTexture2D* Atlas, const FBox2D& Rect, FName WidgetName)
	{
		UImage* Image = Tree->ConstructWidget<UImage>(UImage::StaticClass(), WidgetName);
		Image->SetBrush(LoginWidgetMakeAtlasBrush(Atlas, Rect));
		Image->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Image;
	}

	UTextBlock* LoginWidgetMakeText(UWidgetTree* Tree, const FString& Text, const FLinearColor& Color, int32 Size,
		FName WidgetName)
	{
		UTextBlock* Block = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), WidgetName);
		Block->SetText(FText::FromString(Text));
		Block->SetColorAndOpacity(FSlateColor(Color));
		FSlateFontInfo Font = Block->GetFont();
		Font.Size = Size;
		Block->SetFont(Font);
		Block->SetShadowOffset(FVector2D(1.f, 1.f));
		Block->SetShadowColorAndOpacity(FLinearColor(0.04f, 0.04f, 0.04f, 1.f));
		Block->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Block;
	}

	void LoginWidgetPlace(UCanvasPanel* Canvas, UWidget* Child, float X, float Y, float Width, float Height)
	{
		if (!Canvas || !Child)
		{
			return;
		}
		if (UCanvasPanelSlot* ChildSlot = Canvas->AddChildToCanvas(Child))
		{
			ChildSlot->SetAnchors(FAnchors(0.f, 0.f));
			ChildSlot->SetAlignment(FVector2D(0.f, 0.f));
			ChildSlot->SetPosition(FVector2D(X, Y));
			ChildSlot->SetSize(FVector2D(Width, Height));
			ChildSlot->SetAutoSize(false);
		}
	}

	FButtonStyle LoginWidgetMakeButtonStyle(UTexture2D* Atlas)
	{
		FButtonStyle Style = FButtonStyle::GetDefault();
		if (Atlas)
		{
			Style.SetNormal(LoginWidgetMakeAtlasBrush(Atlas, LoginWidgetButtonNormal));
			Style.SetHovered(LoginWidgetMakeAtlasBrush(Atlas, LoginWidgetButtonOver));
			Style.SetPressed(LoginWidgetMakeAtlasBrush(Atlas, LoginWidgetButtonPress));
			Style.SetDisabled(LoginWidgetMakeAtlasBrush(Atlas, LoginWidgetButtonNormal));
		}
		else
		{
			Style.SetNormal(FSlateColorBrush(FLinearColor(0.10f, 0.11f, 0.14f, 0.90f)));
			Style.SetHovered(FSlateColorBrush(FLinearColor(0.22f, 0.19f, 0.14f, 0.96f)));
			Style.SetPressed(FSlateColorBrush(FLinearColor(0.34f, 0.27f, 0.14f, 1.f)));
			Style.SetDisabled(FSlateColorBrush(FLinearColor(0.07f, 0.07f, 0.09f, 0.60f)));
		}
		Style.SetDisabledForeground(FSlateColor(LoginWidgetDim));
		return Style;
	}

	UButton* LoginWidgetMakeButton(UWidgetTree* Tree, UTexture2D* Atlas, const FString& Caption, int32 FontSize,
		const FLinearColor& TextColor, FName WidgetName, FName TextName, UTextBlock** OutText)
	{
		ULXJPanelButton* Button = Tree->ConstructWidget<ULXJPanelButton>(ULXJPanelButton::StaticClass(), WidgetName);
		Button->SetStyle(LoginWidgetMakeButtonStyle(Atlas));
		UTextBlock* Label = LoginWidgetMakeText(Tree, Caption, TextColor, FontSize, TextName);
		Label->SetJustification(ETextJustify::Center);
		Button->SetContent(Label);
		if (OutText)
		{
			*OutText = Label;
		}
		return Button;
	}

	// LXJ-543: fixed IDDlg #BTNCLICKSOUND 53/54 resolve through SoundList.bin to
	// /Game/Replica/Audio/Loose/interface/in_button_ok and in_button_cancel. Official UMG path:
	// the button style's ClickedSlateSound (SButton plays it via FSlateApplication::PlaySound).
	void LoginSetButtonClickSound(UButton* Button, const TCHAR* SoundPath)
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
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: click sound %s = %s"), *Button->GetName(),
			*GetNameSafe(Button->GetStyle().ClickedSlateSound.GetResourceObject()));
	}

	UEditableTextBox* LoginWidgetMakeEditBox(UWidgetTree* Tree, FName WidgetName, bool bSecret)
	{
		UEditableTextBox* Box = Tree->ConstructWidget<UEditableTextBox>(UEditableTextBox::StaticClass(), WidgetName);
		// The atlas image behind the box is the background; the text box itself is transparent with
		// white text at x=10 (the same treatment as the creation name box).
		FEditableTextBoxStyle Style = FEditableTextBoxStyle::GetDefault();
		const FSlateBrush Empty = FSlateColorBrush(FLinearColor::Transparent);
		Style.SetBackgroundImageNormal(Empty);
		Style.SetBackgroundImageHovered(Empty);
		Style.SetBackgroundImageFocused(Empty);
		Style.SetBackgroundImageReadOnly(Empty);
		Style.SetForegroundColor(FSlateColor(LoginWidgetScriptWhite));
		Style.SetFocusedForegroundColor(FSlateColor(LoginWidgetScriptWhite));
		Style.SetPadding(FMargin(10.f, 0.f, 0.f, 0.f));
		Style.TextStyle.Font.Size = 11;
		Box->SetWidgetStyle(Style);
		Box->SetIsPassword(bSecret);
		return Box;
	}
}

TSharedRef<SWidget> ULXJLoginWidget::RebuildWidget()
{
	BuildTree();
	return Super::RebuildWidget();
}

void ULXJLoginWidget::NativeConstruct()
{
	Super::NativeConstruct();
	// Keep the existing readback line (LXJ-497): checks/log scans look for LOGIN: HUD up.
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: HUD up (create-character entry points at the creation scene)"));
}

void ULXJLoginWidget::BuildTree()
{
	if (!WidgetTree || WidgetTree->RootWidget)
	{
		return;
	}

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), FName(TEXT("LoginRoot")));
	Root->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	WidgetTree->RootWidget = Root;

	UTexture2D* Atlas = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_CharMakeAtlas.T_CharMakeAtlas"));

	// LXJ-555: owner screenshots 01/02 show the same two login bars as the creation screen (LXJ-506),
	// drawn behind the dialog, plus the 16+ CADPA badge at the top-right corner.
	if (UTexture2D* BarTopTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarTop.T_LoginBarTop")))
	{
		UImage* BarTop = LoginWidgetMakeFullTextureImage(WidgetTree, BarTopTexture, FName(TEXT("LoginBarTop")),
			FVector2D(1024.f, 128.f));
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarTop))
		{
			BarSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 0.f));
			BarSlot->SetOffsets(FMargin(0.f, 0.f, 0.f, 128.f));
		}
	}
	if (UTexture2D* BarBottomTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarBottom.T_LoginBarBottom")))
	{
		UImage* BarBottom = LoginWidgetMakeFullTextureImage(WidgetTree, BarBottomTexture, FName(TEXT("LoginBarBottom")),
			FVector2D(1024.f, 128.f));
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarBottom))
		{
			BarSlot->SetAnchors(FAnchors(0.f, 1.f, 1.f, 1.f));
			// same bottom-anchor FMargin as LXJ-506: Top=-128 (position delta), Bottom=128 (size).
			BarSlot->SetOffsets(FMargin(0.f, -128.f, 0.f, 128.f));
		}
	}
	if (UTexture2D* BadgeTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/Login/T_AgeBadge.T_AgeBadge")))
	{
		UImage* Badge = LoginWidgetMakeFullTextureImage(WidgetTree, BadgeTexture, FName(TEXT("LoginAgeBadge")),
			FVector2D(94.f, 119.f));
		if (UCanvasPanelSlot* BadgeSlot = Root->AddChildToCanvas(Badge))
		{
			BadgeSlot->SetAnchors(FAnchors(1.f, 0.f, 1.f, 0.f));
			BadgeSlot->SetAlignment(FVector2D(1.f, 0.f));
			BadgeSlot->SetPosition(FVector2D(-28.f, 23.f));
			BadgeSlot->SetSize(FVector2D(94.f, 119.f));
			BadgeSlot->SetAutoSize(false);
		}
	}

	// IDDlg_N3: #POINT 412 279 196 150, #SCREENBASE 5 #WINDOWBASE 5 #OFFSET 0 -30.
	// Anchor 5 is the centre anchor: the 196x150 dialog sits at the viewport centre offset (0, -30).
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), FName(TEXT("LoginDialogSize")));
	Box->SetWidthOverride(196.f);
	Box->SetHeightOverride(150.f);
	Box->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	if (UCanvasPanelSlot* DialogSlot = Root->AddChildToCanvas(Box))
	{
		DialogSlot->SetAnchors(FAnchors(0.5f, 0.5f));
		DialogSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		DialogSlot->SetPosition(FVector2D(0.f, -30.f));
		DialogSlot->SetSize(FVector2D(196.f, 150.f));
		DialogSlot->SetAutoSize(false);
	}

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),
		FName(TEXT("LoginDialogCanvas")));
	Canvas->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Box->AddChild(Canvas);

	// #BASICIMAGE (0 702 0 898 150) = atlas rect (702,0)-(898,150), 196x150.
	if (Atlas)
	{
		LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(WidgetTree, Atlas, LoginWidgetDialogPlateRect, FName(TEXT("LoginDialogBack"))),
			0.f, 0.f, 196.f, 150.f);
	}
	else
	{
		UBorder* Fallback = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), FName(TEXT("LoginDialogBack")));
		Fallback->SetBrushColor(LoginWidgetBack);
		Fallback->SetPadding(FMargin(0.f));
		Fallback->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		LoginWidgetPlace(Canvas, Fallback, 0.f, 0.f, 196.f, 150.f);
	}

	// LXJ-525: #CAPTIONRECT 0 0 196 20 + #MOVEABLE 1: transparent visible hit target over the caption;
	// the UUserWidget NativeOnMouse* handlers (below) move the dialog slot while it is dragged.
	{
		UImage* DragHandle = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(),
			FName(TEXT("LoginDialogDrag")));
		DragHandle->SetBrush(FSlateColorBrush(FLinearColor::Transparent));
		DragHandle->SetVisibility(ESlateVisibility::Visible);
		LoginWidgetPlace(Canvas, DragHandle, 0.f, 0.f, 196.f, 20.f);
	}

	// Title $STATIC (15,3) #TEXT 170 = 连接, #FONTIDX 2, white with a (1,1) shadow.
	UTextBlock* Title = LoginWidgetMakeText(WidgetTree, TEXT("连接"), LoginWidgetScriptWhite, 13, FName(TEXT("LoginTitle")));
	Title->SetJustification(ETextJustify::Left);
	LoginWidgetPlace(Canvas, Title, 15.f, 3.f, 180.f, 16.f);

	// LXJ-555 IDDlg_N3: labels $STATIC (20,32,30,18) #TEXT 23 = 账号 and (20,60,30,18) #TEXT 24 = 密码.
	UTextBlock* IdLabel = LoginWidgetMakeText(WidgetTree, TEXT("账号"), LoginWidgetScriptWhite, 11, FName(TEXT("LoginIdLabel")));
	IdLabel->SetJustification(ETextJustify::Left);
	LoginWidgetPlace(Canvas, IdLabel, 20.f, 32.f, 30.f, 18.f);

	UTextBlock* PasswordLabel = LoginWidgetMakeText(WidgetTree, TEXT("密码"), LoginWidgetScriptWhite, 11,
		FName(TEXT("LoginPasswordLabel")));
	PasswordLabel->SetJustification(ETextJustify::Left);
	LoginWidgetPlace(Canvas, PasswordLabel, 20.f, 60.f, 30.f, 18.f);

	// Edit boxes: #POINT (58,31,120,21) MT_IDEDITBOX and (58,59,120,21) MT_PWDEDITBOX, both on atlas
	// rect (852,195)-(972,216); the password box carries #SECRET 1.
	if (Atlas)
	{
		LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(WidgetTree, Atlas, LoginWidgetEditBoxRect, FName(TEXT("LoginIdBoxBack"))),
			58.f, 31.f, 120.f, 21.f);
		LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(WidgetTree, Atlas, LoginWidgetEditBoxRect, FName(TEXT("LoginPasswordBoxBack"))),
			58.f, 59.f, 120.f, 21.f);
	}
	IdBox = LoginWidgetMakeEditBox(WidgetTree, FName(TEXT("LoginIdBox")), false);
	LoginWidgetPlace(Canvas, IdBox, 58.f, 31.f, 120.f, 21.f);
	PasswordBox = LoginWidgetMakeEditBox(WidgetTree, FName(TEXT("LoginPasswordBox")), true);
	LoginWidgetPlace(Canvas, PasswordBox, 58.f, 59.f, 120.f, 21.f);

	// LXJ-555: 保存账号 check box (IDDlg_N3 MT_CB_IDSAVE at 24,86,16,16; #SETCHECK 0 = unchecked).
	// The 18x18 cells come from T_LoginCheckbox (fixed CN2025 page 201 = 2D/6.tif).  Toggling only
	// changes the widget state and logs; there is no account store to persist it to.
	if (UTexture2D* CheckTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/Login/T_LoginCheckbox.T_LoginCheckbox")))
	{
		FCheckBoxStyle Style = FCheckBoxStyle::GetDefault();
		Style.SetCheckBoxType(ESlateCheckBoxType::CheckBox);
		const FSlateBrush Unchecked = LoginWidgetMakeRegionBrush(CheckTexture, 18.f, 36.f, LoginWidgetCheckboxUnchecked);
		const FSlateBrush Checked = LoginWidgetMakeRegionBrush(CheckTexture, 18.f, 36.f, LoginWidgetCheckboxChecked);
		Style.SetUncheckedImage(Unchecked);
		Style.SetUncheckedHoveredImage(Unchecked);
		Style.SetUncheckedPressedImage(Unchecked);
		Style.SetCheckedImage(Checked);
		Style.SetCheckedHoveredImage(Checked);
		Style.SetCheckedPressedImage(Checked);
		Style.SetPadding(FMargin(0.f));
		Style.SetForegroundColor(FSlateColor(LoginWidgetScriptWhite));
		SaveAccountCheck = WidgetTree->ConstructWidget<UCheckBox>(UCheckBox::StaticClass(), FName(TEXT("LoginSaveAccount")));
		SaveAccountCheck->SetWidgetStyle(Style);
		SaveAccountCheck->SetIsChecked(false);
		SaveAccountCheck->OnCheckStateChanged.AddDynamic(this, &ULXJLoginWidget::OnSaveAccountChanged);
		LoginWidgetPlace(Canvas, SaveAccountCheck, 24.f, 86.f, 16.f, 16.f);
	}
	UTextBlock* SaveAccountText = LoginWidgetMakeText(WidgetTree, TEXT("保存账号"), LoginWidgetScriptWhite, 11,
		FName(TEXT("LoginSaveAccountText")));
	SaveAccountText->SetJustification(ETextJustify::Left);
	LoginWidgetPlace(Canvas, SaveAccountText, 43.f, 84.f, 90.f, 18.f);

	// LXJ-555: two buttons above the dialog - 游戏官网 (MT_BTN_SITE, 25,-30,70,21) and 账号注册
	// (MT_BTN_REGIST, 102,-30,70,21).  70x21 atlas rects (700,692)-(770,713) / press (700,734)-(770,755).
	if (Atlas)
	{
		UTextBlock* SiteText = nullptr;
		UButton* SiteButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("游戏官网"), 11, LoginWidgetScriptInk,
			FName(TEXT("Button_Site")), FName(TEXT("SiteButtonText")), &SiteText);
		SiteButton->SetStyle(LoginWidgetMakeTopButtonStyle(Atlas));
		SiteButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnSiteClicked);
		LoginWidgetPlace(Canvas, SiteButton, 25.f, -30.f, 70.f, 21.f);

		UTextBlock* RegisterText = nullptr;
		UButton* RegisterButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("账号注册"), 11, LoginWidgetScriptInk,
			FName(TEXT("Button_Register")), FName(TEXT("RegisterButtonText")), &RegisterText);
		RegisterButton->SetStyle(LoginWidgetMakeTopButtonStyle(Atlas));
		RegisterButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnRegisterClicked);
		LoginWidgetPlace(Canvas, RegisterButton, 102.f, -30.f, 70.f, 21.f);
	}

	// Buttons ($BTN): 登录 (25, MT_OKBTN) at (37,114,56,19), 取消 (224, MT_ENDBTN) at (107,114,56,19);
	// both 56x19 with the atlas normal/over/press rects (791,152..847,209) and text 225,225,225.
	UTextBlock* LoginText = nullptr;
	LoginButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("登录"), 11, LoginWidgetScriptInk,
		FName(TEXT("Button_Login")), FName(TEXT("LoginButtonText")), &LoginText);
	LoginButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnLoginClicked);
	// Fixed IDDlg: MT_OKBTN #BTNCLICKSOUND 53 = interface\IN_button_OK.wav.
	LoginSetButtonClickSound(LoginButton, TEXT("/Game/Replica/Audio/Loose/interface/in_button_ok.in_button_ok"));
	LoginWidgetPlace(Canvas, LoginButton, 37.f, 114.f, 56.f, 19.f);

	UTextBlock* CancelText = nullptr;
	UButton* Cancel = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("取消"), 11, LoginWidgetScriptInk,
		FName(TEXT("Button_Cancel")), FName(TEXT("CancelButtonText")), &CancelText);
	Cancel->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnCancelClicked);
	// Fixed IDDlg: MT_ENDBTN #BTNCLICKSOUND 54 = interface\IN_button_Cancel.wav.
	LoginSetButtonClickSound(Cancel, TEXT("/Game/Replica/Audio/Loose/interface/in_button_cancel.in_button_cancel"));
	// The client's cancel closes the login screen / exits the game; the project has no exit flow, so
	// the button is disabled rather than closing the editor or game.
	Cancel->SetIsEnabled(false);
	LoginWidgetPlace(Canvas, Cancel, 107.f, 114.f, 56.f, 19.f);

	// LXJ-556: the first login screen is the server list (owner screenshot 01); the connection dialog
	// above stays Collapsed until the server list's 连接 button is clicked.
	Box->SetVisibility(ESlateVisibility::Collapsed);
	BuildServerList(Root);
}

void ULXJLoginWidget::BuildServerList(UCanvasPanel* Root)
{
	if (!Root || GetWidgetFromName(TEXT("ServerListSize")))
	{
		return;
	}

	// LXJ-556: 251x388 server list dialog, centre anchored with offset (0,-27) - the owner
	// screenshot 01 pixel measurement (Assets/UI/login_ui/server_list_layout.json).
	// ServerListDlg.bin is blocked (unknown key), so this layer is screenshot-derived: the four
	// server names/numbers are the screenshot sample, not a server-list service.
	USizeBox* Size = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), FName(TEXT("ServerListSize")));
	Size->SetWidthOverride(251.f);
	Size->SetHeightOverride(388.f);
	Size->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	if (UCanvasPanelSlot* LayerSlot = Root->AddChildToCanvas(Size))
	{
		LayerSlot->SetAnchors(FAnchors(0.5f, 0.5f));
		LayerSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		LayerSlot->SetPosition(FVector2D(0.f, -27.f));
		LayerSlot->SetSize(FVector2D(251.f, 388.f));
		LayerSlot->SetAutoSize(false);
	}

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),
		FName(TEXT("ServerListCanvas")));
	Canvas->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Size->AddChild(Canvas);

	UTexture2D* Atlas = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_CharMakeAtlas.T_CharMakeAtlas"));
	if (Atlas)
	{
		// The old 196x150 dialog plate split in two: title strip (scaled 1.28x to 251x29) and body
		// (scaled to 251x359).  The server-list dialog's own plate is not in the decoded data.
		LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(WidgetTree, Atlas,
			FBox2D(FVector2D(702.f, 0.f), FVector2D(898.f, 20.f)), FName(TEXT("ServerListTitleBar"))),
			0.f, 0.f, 251.f, 29.f);
		LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(WidgetTree, Atlas,
			FBox2D(FVector2D(702.f, 20.f), FVector2D(898.f, 150.f)), FName(TEXT("ServerListBody"))),
			0.f, 29.f, 251.f, 359.f);
	}

	UTextBlock* Title = LoginWidgetMakeText(WidgetTree, TEXT("服务器列表"), LoginWidgetScriptWhite, 15,
		FName(TEXT("ServerListTitleText")));
	Title->SetJustification(ETextJustify::Left);
	LoginWidgetPlace(Canvas, Title, 14.f, 3.f, 180.f, 26.f);

	// Header strip sampled at (14,23,33) in the owner screenshot.
	UBorder* Header = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), FName(TEXT("ServerListHeaderBar")));
	Header->SetBrushColor(FLinearColor(0.018f, 0.028f, 0.040f, 0.94f));
	Header->SetPadding(FMargin(0.f));
	Header->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	LoginWidgetPlace(Canvas, Header, 30.f, 30.f, 200.f, 20.f);

	UTextBlock* HeaderText = LoginWidgetMakeText(WidgetTree, TEXT("服务器名称"), LoginWidgetScriptWhite, 13,
		FName(TEXT("ServerListHeaderText")));
	HeaderText->SetJustification(ETextJustify::Center);
	LoginWidgetPlace(Canvas, HeaderText, 30.f, 30.f, 200.f, 20.f);

	const TCHAR* Numbers[4] = {TEXT("1"), TEXT("2"), TEXT("3"), TEXT("4")};
	const TCHAR* Names[4] = {TEXT("剑啸苍穹(新服)"), TEXT("群雄逐鹿"), TEXT("金戈铁马"), TEXT("卧虎藏龙")};
	for (int32 Row = 0; Row < 4; ++Row)
	{
		const float Top = 82.f + 25.f * Row;
		const FLinearColor RowColor = (Row == SelectedServerIndex) ? FLinearColor(1.f, 0.93f, 0.17f, 1.f)
			: FLinearColor(1.f, 1.f, 1.f, 1.f);
		UTextBlock* NumberText = LoginWidgetMakeText(WidgetTree, Numbers[Row], RowColor, 13,
			FName(*FString::Printf(TEXT("ServerRow%dNumber"), Row)));
		NumberText->SetJustification(ETextJustify::Center);
		LoginWidgetPlace(Canvas, NumberText, 24.f, Top, 26.f, 22.f);

		UTextBlock* NameText = LoginWidgetMakeText(WidgetTree, Names[Row], RowColor, 13,
			FName(*FString::Printf(TEXT("ServerRow%dName"), Row)));
		NameText->SetJustification(ETextJustify::Left);
		LoginWidgetPlace(Canvas, NameText, 98.f, Top, 148.f, 22.f);

		// Transparent row hit target on top of the number/name texts (they are SelfHitTestInvisible).
		UButton* RowButton = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(),
			FName(*FString::Printf(TEXT("ServerRow%dButton"), Row)));
		FButtonStyle RowStyle = FButtonStyle::GetDefault();
		RowStyle.SetNormal(FSlateColorBrush(FLinearColor::Transparent));
		RowStyle.SetHovered(FSlateColorBrush(FLinearColor(1.f, 1.f, 1.f, 0.08f)));
		RowStyle.SetPressed(FSlateColorBrush(FLinearColor(1.f, 1.f, 1.f, 0.16f)));
		RowStyle.SetDisabled(FSlateColorBrush(FLinearColor::Transparent));
		RowButton->SetStyle(RowStyle);
		RowButton->SetVisibility(ESlateVisibility::Visible);
		LoginWidgetPlace(Canvas, RowButton, 20.f, Top - 2.f, 210.f, 26.f);
		switch (Row)
		{
		case 0: RowButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerRow0Clicked); break;
		case 1: RowButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerRow1Clicked); break;
		case 2: RowButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerRow2Clicked); break;
		default: RowButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerRow3Clicked); break;
		}
	}

	UTextBlock* ConnectText = nullptr;
	UButton* ConnectButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("连接"), 12,
		FLinearColor(1.f, 0.93f, 0.52f, 1.f), FName(TEXT("Button_ServerConnect")),
		FName(TEXT("ServerConnectText")), &ConnectText);
	ConnectButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerConnectClicked);
	LoginWidgetPlace(Canvas, ConnectButton, 41.f, 349.f, 74.f, 19.f);

	UTextBlock* ExitText = nullptr;
	UButton* ExitButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("退出"), 12,
		FLinearColor(1.f, 1.f, 1.f, 1.f), FName(TEXT("Button_ServerExit")),
		FName(TEXT("ServerExitText")), &ExitText);
	ExitButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerExitClicked);
	LoginWidgetPlace(Canvas, ExitButton, 139.f, 349.f, 74.f, 19.f);
}

void ULXJLoginWidget::SelectServer(int32 Index)
{
	if (Index < 0 || Index > 3)
	{
		return;
	}
	SelectedServerIndex = Index;
	for (int32 Row = 0; Row < 4; ++Row)
	{
		const FLinearColor RowColor = (Row == Index) ? FLinearColor(1.f, 0.93f, 0.17f, 1.f)
			: FLinearColor(1.f, 1.f, 1.f, 1.f);
		if (UTextBlock* NumberText = Cast<UTextBlock>(GetWidgetFromName(
			FName(*FString::Printf(TEXT("ServerRow%dNumber"), Row)))))
		{
			NumberText->SetColorAndOpacity(FSlateColor(RowColor));
		}
		if (UTextBlock* NameText = Cast<UTextBlock>(GetWidgetFromName(
			FName(*FString::Printf(TEXT("ServerRow%dName"), Row)))))
		{
			NameText->SetColorAndOpacity(FSlateColor(RowColor));
		}
	}
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: server row %d selected"), Index + 1);
}

void ULXJLoginWidget::OnServerRow0Clicked() { SelectServer(0); }
void ULXJLoginWidget::OnServerRow1Clicked() { SelectServer(1); }
void ULXJLoginWidget::OnServerRow2Clicked() { SelectServer(2); }
void ULXJLoginWidget::OnServerRow3Clicked() { SelectServer(3); }

void ULXJLoginWidget::OnServerConnectClicked()
{
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: server connect -> login dialog"));
	if (UWidget* Layer = GetWidgetFromName(TEXT("ServerListSize")))
	{
		Layer->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (UWidget* Dialog = GetWidgetFromName(TEXT("LoginDialogSize")))
	{
		Dialog->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	}
}

void ULXJLoginWidget::OnServerExitClicked()
{
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: server list exit clicked (no exit flow)"));
}

void ULXJLoginWidget::OnLoginClicked()
{
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	if (!Flow)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: button login ignored (no flow subsystem)"));
		return;
	}
	// No account service exists in the project: the login button keeps the front-end's working route
	// (the old HUD's create-character entry) and does not validate or send the credentials.
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: button login -> character creation"));
	Flow->StartCharMake();
}

void ULXJLoginWidget::OnCancelClicked()
{
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: button cancel ignored (no exit flow)"));
}

// LXJ-555: IDDlg_N3 adds MT_BTN_SITE 游戏官网 / MT_BTN_REGIST 账号注册 (both #FUNC MT_BtnCNFunc) and
// MT_CB_IDSAVE 保存账号 (#FUNC MT_CheckBoxIDSaveFunc).  The client function bodies / URLs are not
// recovered, so these handlers only log the click / state and never open a browser or write disk.
void ULXJLoginWidget::OnSiteClicked()
{
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: button site clicked (official URL not resolved; no browser)"));
}

void ULXJLoginWidget::OnRegisterClicked()
{
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: button register clicked (official URL not resolved; no browser)"));
}

void ULXJLoginWidget::OnSaveAccountChanged(bool bIsChecked)
{
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: save account checkbox = %d (widget state only, not persisted)"),
		bIsChecked ? 1 : 0);
}

int32 ULXJLoginWidget::RunPanelCheck(FString& OutReport)
{
	int32 Failures = 0;
	auto Check = [&OutReport, &Failures](bool bCondition, const FString& Message)
	{
		if (!bCondition)
		{
			++Failures;
			OutReport += FString::Printf(TEXT("FAIL %s\n"), *Message);
		}
	};
	auto Find = [this](const TCHAR* WidgetName) -> UWidget*
	{
		return GetWidgetFromName(FName(WidgetName));
	};
	auto TextOf = [&Find](const TCHAR* TextName) -> FString
	{
		const UTextBlock* Block = Cast<UTextBlock>(Find(TextName));
		return Block ? Block->GetText().ToString() : FString();
	};

	USizeBox* Box = Cast<USizeBox>(Find(TEXT("LoginDialogSize")));
	Check(Box != nullptr, TEXT("LoginDialogSize missing"));
	if (Box)
	{
		Check(FMath::IsNearlyEqual(Box->GetWidthOverride(), 196.f, 0.01f) &&
			FMath::IsNearlyEqual(Box->GetHeightOverride(), 150.f, 0.01f),
			FString::Printf(TEXT("dialog size %.0fx%.0f != 196x150"),
				Box->GetWidthOverride(), Box->GetHeightOverride()));
		if (UCanvasPanelSlot* DialogSlot = Cast<UCanvasPanelSlot>(Box->Slot))
		{
			const FAnchors Anchors = DialogSlot->GetAnchors();
			Check(FMath::IsNearlyEqual(Anchors.Minimum.X, 0.5f, 0.001f) &&
				FMath::IsNearlyEqual(Anchors.Minimum.Y, 0.5f, 0.001f) &&
				FMath::IsNearlyEqual(Anchors.Maximum.X, 0.5f, 0.001f) &&
				FMath::IsNearlyEqual(Anchors.Maximum.Y, 0.5f, 0.001f), TEXT("dialog not anchored centre"));
			Check(DialogSlot->GetAlignment().Equals(FVector2D(0.5f, 0.5f), 0.01f),
				TEXT("dialog alignment != (0.5,0.5)"));
			Check(DialogSlot->GetPosition().Equals(FVector2D(0.f, -30.f), 0.01f),
				FString::Printf(TEXT("dialog position %s != (0,-30)"), *DialogSlot->GetPosition().ToString()));
			Check(DialogSlot->GetSize().Equals(FVector2D(196.f, 150.f), 0.01f),
				FString::Printf(TEXT("dialog slot size %s != (196,150)"), *DialogSlot->GetSize().ToString()));
		}
		else
		{
			Check(false, TEXT("dialog slot is not a canvas slot"));
		}
	}

	// LXJ-539: was `Back`, which shadowed LXJHUD.cpp's anonymous-namespace `Back` once unity rebuilt
	// this file together with LXJHUD.cpp (C4459) - same unity-collision rule as L103.
	UImage* BackImage = Cast<UImage>(Find(TEXT("LoginDialogBack")));
	Check(BackImage != nullptr && BackImage->GetBrush().GetResourceObject() != nullptr, TEXT("LoginDialogBack/atlas missing"));
	Check(TextOf(TEXT("LoginTitle")) == TEXT("连接"), TEXT("title text != 连接"));
	Check(TextOf(TEXT("LoginIdLabel")) == TEXT("账号"), TEXT("id label text != 账号"));
	Check(TextOf(TEXT("LoginPasswordLabel")) == TEXT("密码"), TEXT("password label text != 密码"));

	auto CheckPlacement = [&Find, &Check](const TCHAR* WidgetName, float X, float Y, float Width, float Height)
	{
		UWidget* Child = Find(WidgetName);
		Check(Child != nullptr, FString::Printf(TEXT("%s missing"), WidgetName));
		if (!Child)
		{
			return;
		}
		if (UCanvasPanelSlot* ChildSlot = Cast<UCanvasPanelSlot>(Child->Slot))
		{
			Check(ChildSlot->GetPosition().Equals(FVector2D(X, Y), 0.01f) &&
				ChildSlot->GetSize().Equals(FVector2D(Width, Height), 0.01f),
				FString::Printf(TEXT("%s slot %s/%s != (%g,%g)/(%g,%g)"), WidgetName,
					*ChildSlot->GetPosition().ToString(), *ChildSlot->GetSize().ToString(), X, Y, Width, Height));
		}
		else
		{
			Check(false, FString::Printf(TEXT("%s slot is not a canvas slot"), WidgetName));
		}
	};

	UEditableTextBox* Id = Cast<UEditableTextBox>(Find(TEXT("LoginIdBox")));
	UEditableTextBox* Password = Cast<UEditableTextBox>(Find(TEXT("LoginPasswordBox")));
	Check(Id != nullptr && !Id->GetIsPassword() && Id->GetText().IsEmpty(),
		TEXT("id edit box missing/secret/not empty"));
	Check(Password != nullptr && Password->GetIsPassword() && Password->GetText().IsEmpty(),
		TEXT("password edit box missing/not secret/not empty"));
	CheckPlacement(TEXT("LoginIdLabel"), 20.f, 32.f, 30.f, 18.f);
	CheckPlacement(TEXT("LoginPasswordLabel"), 20.f, 60.f, 30.f, 18.f);
	CheckPlacement(TEXT("LoginIdBox"), 58.f, 31.f, 120.f, 21.f);
	CheckPlacement(TEXT("LoginPasswordBox"), 58.f, 59.f, 120.f, 21.f);
	Check(Cast<UImage>(Find(TEXT("LoginIdBoxBack"))) != nullptr &&
		Cast<UImage>(Find(TEXT("LoginPasswordBoxBack"))) != nullptr, TEXT("edit box background images missing"));

	UButton* Login = Cast<UButton>(Find(TEXT("Button_Login")));
	UButton* Cancel = Cast<UButton>(Find(TEXT("Button_Cancel")));
	Check(Login && Login->GetIsEnabled() && TextOf(TEXT("LoginButtonText")) == TEXT("登录"),
		TEXT("login button missing/disabled/text"));
	Check(Cancel && !Cancel->GetIsEnabled() && TextOf(TEXT("CancelButtonText")) == TEXT("取消"),
		TEXT("cancel button should be disabled with text 取消"));
	// LXJ-543: fixed #BTNCLICKSOUND 53/54 -> SoundList interface\IN_button_OK / IN_button_Cancel.
	USoundBase* OkSound = LoadObject<USoundBase>(nullptr,
		TEXT("/Game/Replica/Audio/Loose/interface/in_button_ok.in_button_ok"));
	USoundBase* CancelSound = LoadObject<USoundBase>(nullptr,
		TEXT("/Game/Replica/Audio/Loose/interface/in_button_cancel.in_button_cancel"));
	Check(OkSound != nullptr && CancelSound != nullptr, TEXT("login click sound assets missing"));
	Check(Login && OkSound && Login->GetStyle().ClickedSlateSound.GetResourceObject() == OkSound,
		TEXT("login button clicked sound != in_button_ok"));
	Check(Cancel && CancelSound && Cancel->GetStyle().ClickedSlateSound.GetResourceObject() == CancelSound,
		TEXT("cancel button clicked sound != in_button_cancel"));
	CheckPlacement(TEXT("Button_Login"), 37.f, 114.f, 56.f, 19.f);
	CheckPlacement(TEXT("Button_Cancel"), 107.f, 114.f, 56.f, 19.f);

	// ---- LXJ-555: IDDlg_N3 extras (top buttons + 保存账号) + owner-shot login bars / 16+ badge ----
	UButton* SiteButton = Cast<UButton>(Find(TEXT("Button_Site")));
	UButton* RegisterButton = Cast<UButton>(Find(TEXT("Button_Register")));
	Check(SiteButton && SiteButton->GetIsEnabled() && TextOf(TEXT("SiteButtonText")) == TEXT("游戏官网") &&
		SiteButton->OnClicked.IsBound(), TEXT("site button missing/disabled/text/binding"));
	Check(RegisterButton && RegisterButton->GetIsEnabled() &&
		TextOf(TEXT("RegisterButtonText")) == TEXT("账号注册") && RegisterButton->OnClicked.IsBound(),
		TEXT("register button missing/disabled/text/binding"));
	CheckPlacement(TEXT("Button_Site"), 25.f, -30.f, 70.f, 21.f);
	CheckPlacement(TEXT("Button_Register"), 102.f, -30.f, 70.f, 21.f);

	UCheckBox* SaveCheck = Cast<UCheckBox>(Find(TEXT("LoginSaveAccount")));
	Check(SaveCheck != nullptr && !SaveCheck->IsChecked(), TEXT("save-account check box missing or not SETCHECK 0"));
	Check(TextOf(TEXT("LoginSaveAccountText")) == TEXT("保存账号"), TEXT("save-account label text != 保存账号"));
	CheckPlacement(TEXT("LoginSaveAccount"), 24.f, 86.f, 16.f, 16.f);
	if (SaveCheck)
	{
		UTexture2D* CheckTexture = LoadObject<UTexture2D>(nullptr,
			TEXT("/Game/UI/Login/T_LoginCheckbox.T_LoginCheckbox"));
		Check(CheckTexture != nullptr && SaveCheck->GetWidgetStyle().UncheckedImage.GetResourceObject() == CheckTexture &&
			SaveCheck->GetWidgetStyle().CheckedImage.GetResourceObject() == CheckTexture,
			TEXT("save-account check box brushes != T_LoginCheckbox"));
	}

	auto CheckSlotAnchors = [&Find, &Check](const TCHAR* WidgetName, float MinX, float MinY, float MaxX, float MaxY)
	{
		UWidget* Child = Find(WidgetName);
		UCanvasPanelSlot* ChildSlot = Child ? Cast<UCanvasPanelSlot>(Child->Slot) : nullptr;
		Check(ChildSlot != nullptr && ChildSlot->GetAnchors().Minimum.Equals(FVector2D(MinX, MinY), 0.001f) &&
			ChildSlot->GetAnchors().Maximum.Equals(FVector2D(MaxX, MaxY), 0.001f),
			FString::Printf(TEXT("%s anchors != (%g,%g,%g,%g)"), WidgetName, MinX, MinY, MaxX, MaxY));
	};
	UImage* BarTop = Cast<UImage>(Find(TEXT("LoginBarTop")));
	UImage* BarBottom = Cast<UImage>(Find(TEXT("LoginBarBottom")));
	UTexture2D* TopBarTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarTop.T_LoginBarTop"));
	UTexture2D* BottomBarTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarBottom.T_LoginBarBottom"));
	Check(BarTop && TopBarTexture && BarTop->GetBrush().GetResourceObject() == TopBarTexture,
		TEXT("LoginBarTop missing / not T_LoginBarTop"));
	Check(BarBottom && BottomBarTexture && BarBottom->GetBrush().GetResourceObject() == BottomBarTexture,
		TEXT("LoginBarBottom missing / not T_LoginBarBottom"));
	CheckSlotAnchors(TEXT("LoginBarTop"), 0.f, 0.f, 1.f, 0.f);
	CheckSlotAnchors(TEXT("LoginBarBottom"), 0.f, 1.f, 1.f, 1.f);

	UImage* Badge = Cast<UImage>(Find(TEXT("LoginAgeBadge")));
	UTexture2D* BadgeTexture = LoadObject<UTexture2D>(nullptr, TEXT("/Game/UI/Login/T_AgeBadge.T_AgeBadge"));
	Check(Badge && BadgeTexture && Badge->GetBrush().GetResourceObject() == BadgeTexture,
		TEXT("LoginAgeBadge missing / not T_AgeBadge"));
	CheckSlotAnchors(TEXT("LoginAgeBadge"), 1.f, 0.f, 1.f, 0.f);
	if (Badge)
	{
		if (UCanvasPanelSlot* BadgeSlot = Cast<UCanvasPanelSlot>(Badge->Slot))
		{
			Check(BadgeSlot->GetAlignment().Equals(FVector2D(1.f, 0.f), 0.01f),
				TEXT("LoginAgeBadge alignment != (1,0)"));
		}
	}
	CheckPlacement(TEXT("LoginAgeBadge"), -28.f, 23.f, 94.f, 119.f);

	// ---- LXJ-556: server list layer (owner screenshot 01 measurement) --------------------------
	USizeBox* ServerListSize = Cast<USizeBox>(Find(TEXT("ServerListSize")));
	Check(ServerListSize != nullptr, TEXT("ServerListSize missing"));
	if (ServerListSize)
	{
		Check(FMath::IsNearlyEqual(ServerListSize->GetWidthOverride(), 251.f, 0.01f) &&
			FMath::IsNearlyEqual(ServerListSize->GetHeightOverride(), 388.f, 0.01f),
			FString::Printf(TEXT("server list size %.0fx%.0f != 251x388"),
				ServerListSize->GetWidthOverride(), ServerListSize->GetHeightOverride()));
		if (UCanvasPanelSlot* LayerSlot = Cast<UCanvasPanelSlot>(ServerListSize->Slot))
		{
			const FAnchors LayerAnchors = LayerSlot->GetAnchors();
			Check(FMath::IsNearlyEqual(LayerAnchors.Minimum.X, 0.5f, 0.001f) &&
				FMath::IsNearlyEqual(LayerAnchors.Minimum.Y, 0.5f, 0.001f) &&
				FMath::IsNearlyEqual(LayerAnchors.Maximum.X, 0.5f, 0.001f) &&
				FMath::IsNearlyEqual(LayerAnchors.Maximum.Y, 0.5f, 0.001f),
				TEXT("server list not anchored centre"));
			Check(LayerSlot->GetAlignment().Equals(FVector2D(0.5f, 0.5f), 0.01f),
				TEXT("server list alignment != (0.5,0.5)"));
			Check(LayerSlot->GetPosition().Equals(FVector2D(0.f, -27.f), 0.01f),
				FString::Printf(TEXT("server list position %s != (0,-27)"), *LayerSlot->GetPosition().ToString()));
			Check(LayerSlot->GetSize().Equals(FVector2D(251.f, 388.f), 0.01f),
				FString::Printf(TEXT("server list slot size %s != (251,388)"), *LayerSlot->GetSize().ToString()));
		}
		else
		{
			Check(false, TEXT("server list slot is not a canvas slot"));
		}
	}
	Check(TextOf(TEXT("ServerListTitleText")) == TEXT("服务器列表"), TEXT("server list title text != 服务器列表"));
	Check(TextOf(TEXT("ServerListHeaderText")) == TEXT("服务器名称"), TEXT("server list header text != 服务器名称"));
	const TCHAR* ExpectedServerNames[4] = {TEXT("剑啸苍穹(新服)"), TEXT("群雄逐鹿"), TEXT("金戈铁马"), TEXT("卧虎藏龙")};
	const TCHAR* ExpectedServerNumbers[4] = {TEXT("1"), TEXT("2"), TEXT("3"), TEXT("4")};
	for (int32 Row = 0; Row < 4; ++Row)
	{
		const FString RowPrefix = FString::Printf(TEXT("ServerRow%d"), Row);
		Check(TextOf(*(RowPrefix + TEXT("Name"))) == ExpectedServerNames[Row],
			FString::Printf(TEXT("server row %d name != %s"), Row, ExpectedServerNames[Row]));
		Check(TextOf(*(RowPrefix + TEXT("Number"))) == ExpectedServerNumbers[Row],
			FString::Printf(TEXT("server row %d number != %s"), Row, ExpectedServerNumbers[Row]));
		CheckPlacement(*(RowPrefix + TEXT("Number")), 24.f, 82.f + 25.f * Row, 26.f, 22.f);
		CheckPlacement(*(RowPrefix + TEXT("Name")), 98.f, 82.f + 25.f * Row, 148.f, 22.f);
		UButton* RowButton = Cast<UButton>(Find(*(RowPrefix + TEXT("Button"))));
		Check(RowButton != nullptr && RowButton->OnClicked.IsBound(),
			FString::Printf(TEXT("server row %d button missing/no click binding"), Row));
	}
	// State-aware: after a real Slate click any row 0..3 may be the selected (yellow) one.
	Check(SelectedServerIndex >= 0 && SelectedServerIndex <= 3, TEXT("selected server index out of range"));
	for (int32 Row = 0; Row < 4; ++Row)
	{
		UTextBlock* RowName = Cast<UTextBlock>(Find(*FString::Printf(TEXT("ServerRow%dName"), Row)));
		if (RowName)
		{
			const float Blue = RowName->GetColorAndOpacity().GetSpecifiedColor().B;
			if (Row == SelectedServerIndex)
			{
				Check(Blue < 0.5f, FString::Printf(TEXT("selected server row %d name is not yellow"), Row));
			}
			else
			{
				Check(Blue > 0.99f, FString::Printf(TEXT("unselected server row %d name is not white"), Row));
			}
		}
	}

	UButton* ServerConnect = Cast<UButton>(Find(TEXT("Button_ServerConnect")));
	UButton* ServerExit = Cast<UButton>(Find(TEXT("Button_ServerExit")));
	Check(ServerConnect && ServerConnect->GetIsEnabled() && ServerConnect->OnClicked.IsBound() &&
		TextOf(TEXT("ServerConnectText")) == TEXT("连接"), TEXT("server connect button missing/disabled/text"));
	Check(ServerExit && ServerExit->GetIsEnabled() && ServerExit->OnClicked.IsBound() &&
		TextOf(TEXT("ServerExitText")) == TEXT("退出"), TEXT("server exit button missing/disabled/text"));
	CheckPlacement(TEXT("Button_ServerConnect"), 41.f, 349.f, 74.f, 19.f);
	CheckPlacement(TEXT("Button_ServerExit"), 139.f, 349.f, 74.f, 19.f);

	const bool bServerListVisible = ServerListSize &&
		ServerListSize->GetVisibility() != ESlateVisibility::Collapsed;
	const bool bDialogVisible = Box &&
		Box->GetVisibility() != ESlateVisibility::Collapsed;
	Check(bServerListVisible != bDialogVisible,
		TEXT("server list and connection dialog visibility should be complementary"));

	if (Failures == 0)
	{
		OutReport += FString::Printf(TEXT("INFO state %s; dialog 196x150 anchor (0.5,0.5) pos (0,-30); title 连接; labels 账号/密码 @y32/60; "),
			bServerListVisible ? TEXT("server-list") : TEXT("connect-dialog"));
		OutReport += TEXT("editboxes id(visible)/pwd(secret) @y31/59; buttons login enabled, cancel disabled; ")
			TEXT("top buttons 游戏官网/账号注册; 保存账号 checkbox unchecked (16x16 @24,86); LoginBarTop/Bottom; ")
			TEXT("LoginAgeBadge 94x119 @top-right (-28,23); ")
			TEXT("server list 251x388 centre (0,-27): title 服务器列表; header 服务器名称; ")
			TEXT("rows 1 剑啸苍穹(新服) [yellow] / 2 群雄逐鹿 / 3 金戈铁马 / 4 卧虎藏龙; buttons 连接 41,349 74x19 / 退出 139,349 74x19\n");
	}
	return Failures;
}

static void LoginRunPanelCheck(UWorld* World)
{
	FString Report;
	int32 Failures = 1;
	ULXJLoginWidget* Panel = nullptr;
	if (World)
	{
		if (ALXJLoginGameMode* GameMode = Cast<ALXJLoginGameMode>(World->GetAuthGameMode()))
		{
			Panel = GameMode->GetLoginPrompt();
		}
	}
	if (!Panel)
	{
		Report = TEXT("FAIL no login widget in the current world (start PIE on L_Login)\n");
	}
	else
	{
		Failures = Panel->RunPanelCheck(Report);
	}
	const FString Summary = FString::Printf(TEXT("LOGIN_PANEL: %s failures=%d\n%s"),
		Failures == 0 ? TEXT("PASS") : TEXT("FAIL"), Failures, *Report);
	const FString Path = FPaths::ProjectSavedDir() / TEXT("scratch/login_panel_check.txt");
	FFileHelper::SaveStringToFile(Summary, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	FString Flat = Summary;
	Flat.ReplaceInline(TEXT("\n"), TEXT(" | "));
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] %s"), *Flat);
}

static FAutoConsoleCommandWithWorld GLoginPanelCheckCommand(
	TEXT("LingXuJie.LoginPanelCheck"),
	TEXT("Verify the login UMG panel on L_Login in PIE (debug check)."),
	FConsoleCommandWithWorldDelegate::CreateStatic(&LoginRunPanelCheck));

FReply ULXJLoginWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (!bDialogDragging && InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton &&
		LXJDialogDrag::IsUnderHandle(this, TEXT("LoginDialogDrag"), InMouseEvent))
	{
		if (UCanvasPanelSlot* DialogSlot = LXJDialogDrag::DialogSlot(this, TEXT("LoginDialogSize")))
		{
			bDialogDragging = true;
			DialogDragStartMouse = LXJDialogDrag::MouseLocal(InGeometry, InMouseEvent);
			DialogDragStartPosition = DialogSlot->GetPosition();
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: panel drag start pos=(%.1f,%.1f)"),
				DialogDragStartPosition.X, DialogDragStartPosition.Y);
			return FReply::Handled().CaptureMouse(TakeWidget());
		}
	}
	return Super::NativeOnMouseButtonDown(InGeometry, InMouseEvent);
}

FReply ULXJLoginWidget::NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (bDialogDragging)
	{
		if (UCanvasPanelSlot* DialogSlot = LXJDialogDrag::DialogSlot(this, TEXT("LoginDialogSize")))
		{
			const FVector2D Local = LXJDialogDrag::MouseLocal(InGeometry, InMouseEvent);
			const FVector2D Desired = DialogDragStartPosition + (Local - DialogDragStartMouse);
			DialogSlot->SetPosition(LXJDialogDrag::ClampPosition(InGeometry, DialogSlot, Desired));
		}
		return FReply::Handled();
	}
	return Super::NativeOnMouseMove(InGeometry, InMouseEvent);
}

FReply ULXJLoginWidget::NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (bDialogDragging && InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		bDialogDragging = false;
		if (UCanvasPanelSlot* DialogSlot = LXJDialogDrag::DialogSlot(this, TEXT("LoginDialogSize")))
		{
			const FVector2D Position = DialogSlot->GetPosition();
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: panel drag end pos=(%.1f,%.1f)"),
				Position.X, Position.Y);
		}
		return FReply::Handled().ReleaseMouseCapture();
	}
	return Super::NativeOnMouseButtonUp(InGeometry, InMouseEvent);
}
