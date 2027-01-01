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
#include "Framework/Application/SlateApplication.h"
#include "Framework/Application/SlateUser.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Input/Events.h"
#include "Kismet/KismetSystemLibrary.h"
#include "LXJCreationWidget.h"
#include "LXJDialogDrag.h"
#include "LXJFlowSubsystem.h"
#include "LXJFrontEndModes.h"
#include "LXJOfflineSave.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Styling/SlateTypes.h"
#include "Sound/SlateSound.h"
#include "Sound/SoundBase.h"
#include "UObject/UnrealType.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/SWindow.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	const FLinearColor LoginWidgetBack(0.03f, 0.04f, 0.06f, 0.86f);
	const FLinearColor LoginWidgetDim(0.55f, 0.60f, 0.70f, 0.60f);

	// LXJ-739: owner ruling 2026-12-30 - the alignment baseline is the original client installed
	// on the owner's machine, not older CN2025 payloads.  Login dialog = IDDlg_N3.bin
	// (Assets/UI/login_ui/login_ui_layout.json): 196x150, labels y32/60, edit boxes y31/59,
	// caption 196x20, plate 196x150, checkbox (24,86,16,16), label (43,84), top buttons y-30.
	// Page 0 of the atlas is /Game/UI/CharMake/T_CharMakeAtlas (Image/2D/1.tif, 1024x1024, alpha in
	// the 4th channel).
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
	// cut from the installed client Image/2D/6.tif (page 201) cells (751,0)-(769,36).
	const FBox2D LoginWidgetCheckboxUnchecked(FVector2D(0.f, 0.f), FVector2D(18.f, 18.f));
	const FBox2D LoginWidgetCheckboxChecked(FVector2D(0.f, 18.f), FVector2D(18.f, 36.f));
	// #FGCOLOR / #TEXTCOLOR / #BTNTEXT: 255,255,255 for text and 225,225,225 for button captions.
	const FLinearColor LoginWidgetScriptInk(225.f / 255.f, 225.f / 255.f, 225.f / 255.f, 1.f);
	const FLinearColor LoginWidgetScriptWhite(1.f, 1.f, 1.f, 1.f);

	// LXJ-726: ServerListDlg.bin / NumberPad.bin atlas regions (identical bytes in the installed
	// client C:\MoyoI\新墨香 and the CN2025 dump).  Every
	// #BASICIMAGE / #OVERIMAGE / #PRESSIMAGE / #HEADIMAGE / #LISTOVERIMAGE tuple is
	// (imageIndex x0 y0 x1 y1); the index selects Image/2D/<name>.tif and index 0 is
	// /Game/UI/CharMake/T_CharMakeAtlas (client Image/2D/1.tif, 1024x1024, imported as RGB).
	const FBox2D LoginWidgetServerListPlateRect(FVector2D(253.f, 0.f), FVector2D(504.f, 389.f));
	const FBox2D LoginWidgetServerListHeadRect(FVector2D(484.f, 580.f), FVector2D(684.f, 600.f));
	const FBox2D LoginWidgetServerListOverRect(FVector2D(1016.f, 257.f), FVector2D(1017.f, 267.f));
	const FBox2D LoginWidgetServerButtonNormal(FVector2D(702.f, 209.f), FVector2D(777.f, 227.f));
	const FBox2D LoginWidgetServerButtonOver(FVector2D(702.f, 228.f), FVector2D(777.f, 246.f));
	const FBox2D LoginWidgetServerButtonPress(FVector2D(702.f, 249.f), FVector2D(777.f, 267.f));
	const FBox2D LoginWidgetNumberPadPlateRect(FVector2D(505.f, 0.f), FVector2D(701.f, 110.f));
	const FBox2D LoginWidgetNumberPadBodyRect(FVector2D(505.f, 244.f), FVector2D(701.f, 344.f));
	const FBox2D LoginWidgetNumberPadKeyNormal(FVector2D(702.f, 152.f), FVector2D(739.f, 171.f));
	const FBox2D LoginWidgetNumberPadKeyOver(FVector2D(702.f, 171.f), FVector2D(739.f, 190.f));
	const FBox2D LoginWidgetNumberPadKeyPress(FVector2D(702.f, 190.f), FVector2D(739.f, 209.f));
	const FBox2D LoginWidgetNumberPadCloseNormal(FVector2D(899.f, 133.f), FVector2D(920.f, 152.f));
	const FBox2D LoginWidgetNumberPadCloseOver(FVector2D(899.f, 113.f), FVector2D(920.f, 132.f));
	const FBox2D LoginWidgetNumberPadClosePress(FVector2D(920.f, 113.f), FVector2D(941.f, 132.f));

	FSlateBrush LoginWidgetMakeAtlasBrush(UTexture2D* Atlas, const FBox2D& Rect);

	FLinearColor LoginWidgetScriptColor(int32 R, int32 G, int32 B)
	{
		return FLinearColor(R / 255.f, G / 255.f, B / 255.f, 1.f);
	}

	// LXJ-734: fixed CN2025 cListCtrl text colours.  cListCtrl::Render (cListCtrl.cpp:127-133) draws each
	// row with RITEM::rgb[j], whose constructor sets 0xffffffff (cReportItem.h:28), and draws each column
	// header with pColumnTextColor[l], defaulted to RGB_HALF(255,255,255) by InsertColoumn
	// (cReportItem.h:84; cScriptManager.cpp:3149 calls it without a colour).  So header and unselected
	// rows are white.  cListCtrl::Render has no selected-row colour logic; the yellow selected row is the
	// original-client screenshot measurement sRGB(255,219,0) (Docs/reference/login_flow/01_server_list.png;
	// sibling cListDialog path ServerListDialog.cpp:112 writes RGBA_MAKE(255,234,0,255)).  FromSRGBColor
	// makes Slate encode the measured sRGB bytes (FLinearColor::ToFColor(true)).
	FLinearColor LoginWidgetServerRowColor(bool bSelected)
	{
		return bSelected ? FLinearColor::FromSRGBColor(FColor(255, 219, 0, 255))
			: LoginWidgetScriptColor(255, 255, 255);
	}

	// LXJ-727: fixed CN2025 IDDlg FONTIDX -> Slate points. cWindowManager.cpp Init maps FONT0 to
	// lfHeight -11 and FONT2 to -14 (face 2002_EYA); cScriptManager.cpp parses the default fontIdx as
	// 0 (cWindow.cpp `m_wFontIdx=0`). Slate FSlateFontInfo.Size is a point size:
	// SlateFontInfo.h:15 RenderDPI = 96; FontCacheFreeType.cpp:119-135
	// RequiredFixedFontPixelSize = ((FixedFontSize * RenderDPI) + 36) / 72 -> px = pt * 96 / 72.
	// So px = pt * 96 / 72, and 11px -> 8.25pt, 14px -> 10.5pt.
	float LoginWidgetFontPointsFromPx(int32 Px)
	{
		return static_cast<float>(Px) * 72.f / 96.f;
	}

	// LXJ-737: the fixed CN2025 login scripts use FONT0/FONT2 face 2002_EYA (cWindowManager.cpp Init,
	// cFont.cpp); that font file is not present anywhere offline (Docs/reports/LXJ-736-eya-font.md).
	// Replacement face: SimSun (the fixed reference rows/header match SimSun at IoU 0.86-1.00,
	// Saved/AgentScratch/lxj737_fontscore.py; hypothesis_only, release phase must replace the licence).
	// Official path: FontFileImportFactory (UnrealEd/Classes/Factories/FontFileImportFactory.h) makes a
	// UFontFace (Engine/FontFace.h) + UFont (Engine/Font.h); FSlateFontInfo(FontObject, Size,
	// TypefaceFontName, OutlineSettings) (SlateCore/Public/Fonts/SlateFontInfo.h:236) binds the UFont's
	// composite font (Font.h:236 GetCompositeFont) to Slate; NAME_None picks its first typeface entry.
	const TCHAR* LoginWidgetScriptFontPath =
		TEXT("/Game/UI/Login/Fonts/T_LoginScriptFont_Font.T_LoginScriptFont_Font");

	const UObject* LoginWidgetScriptFontObject()
	{
		return LoadObject<UObject>(nullptr, LoginWidgetScriptFontPath);
	}

	FSlateFontInfo LoginWidgetMakeScriptFont(float Size, const FSlateFontInfo& StyleTemplate)
	{
		const UObject* ScriptFont = LoginWidgetScriptFontObject();
		if (ScriptFont)
		{
			return FSlateFontInfo(ScriptFont, Size, NAME_None, StyleTemplate.OutlineSettings);
		}
		FSlateFontInfo Fallback = StyleTemplate;
		Fallback.Size = Size;
		return Fallback;
	}

	// LXJ-726: fixed #BTNTEXT triplets (normal / over / press).  Official engine path:
	// FButtonStyle foreground colours (SlateTypes.h:546-557) drive SButton::UpdateForegroundColor
	// (SButton.cpp:242-261); SButton paints its content through SCompoundWidget with
	// FWidgetStyle foreground = the button style colour (SCompoundWidget.cpp:37-46), and a label
	// whose colour is FSlateColor::UseForeground() resolves to that foreground
	// (SlateColor.h:104-111/198-200, STextBlock.cpp:192/307).
	FButtonStyle LoginWidgetMakeThreeStateStyle(UTexture2D* Atlas, const FBox2D& Normal, const FBox2D& Over,
		const FBox2D& Press, const FLinearColor& NormalColor, const FLinearColor& OverColor,
		const FLinearColor& PressColor)
	{
		FButtonStyle Style = FButtonStyle::GetDefault();
		if (Atlas)
		{
			Style.SetNormal(LoginWidgetMakeAtlasBrush(Atlas, Normal));
			Style.SetHovered(LoginWidgetMakeAtlasBrush(Atlas, Over));
			Style.SetPressed(LoginWidgetMakeAtlasBrush(Atlas, Press));
			Style.SetDisabled(LoginWidgetMakeAtlasBrush(Atlas, Normal));
		}
		Style.SetNormalForeground(FSlateColor(NormalColor));
		Style.SetHoveredForeground(FSlateColor(OverColor));
		Style.SetPressedForeground(FSlateColor(PressColor));
		Style.SetDisabledForeground(FSlateColor(LoginWidgetDim));
		return Style;
	}

	// Applies a fixed #BTNTEXT three-state style and switches the label to the button foreground.
	void LoginWidgetApplyButtonTextStyle(UButton* Button, UTexture2D* Atlas, const FBox2D& Normal,
		const FBox2D& Over, const FBox2D& Press, const FLinearColor& NormalColor,
		const FLinearColor& OverColor, const FLinearColor& PressColor)
	{
		if (!Button)
		{
			return;
		}
		Button->SetStyle(LoginWidgetMakeThreeStateStyle(Atlas, Normal, Over, Press, NormalColor, OverColor, PressColor));
		if (UTextBlock* Label = Cast<UTextBlock>(Button->GetContent()))
		{
			Label->SetColorAndOpacity(FSlateColor::UseForeground());
		}
	}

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

	// LXJ-777: reference 01 draws the 1024x128 login bars 1:1 in native pixels, centred horizontally
	// ((W-1024)/2 = 208 at 1440) and wrapped at the screen edges (measured: top-bar pattern period
	// 90 px, the logo widths 101/242 px match the texture 1:1).  Slate Horizontal tiling repeats
	// the texture at its native pixel width (ElementBatcher.cpp: HorizontalTiling = LocalSize.X /
	// TextureWidth, TextureWidth = texture ActualSize), so the tile origin is the widget's left edge;
	// the bar widget starts one texture width left of the centred bar (Left = W/2 - 1536).
	UImage* LoginWidgetMakeTiledBarImage(UWidgetTree* Tree, UTexture2D* Texture, FName WidgetName)
	{
		UImage* Image = Tree->ConstructWidget<UImage>(UImage::StaticClass(), WidgetName);
		FSlateBrush Brush;
		Brush.SetResourceObject(Texture);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.ImageSize = FVector2D(1024.f, 128.f);
		Brush.Tiling = ESlateBrushTileType::Horizontal;
		Image->SetBrush(Brush);
		Image->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Image;
	}

	UImage* LoginWidgetMakeAtlasImage(UWidgetTree* Tree, UTexture2D* Atlas, const FBox2D& Rect, FName WidgetName)
	{
		UImage* Image = Tree->ConstructWidget<UImage>(UImage::StaticClass(), WidgetName);
		Image->SetBrush(LoginWidgetMakeAtlasBrush(Atlas, Rect));
		Image->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Image;
	}

	UTextBlock* LoginWidgetMakeText(UWidgetTree* Tree, const FString& Text, const FLinearColor& Color, float Size,
		FName WidgetName)
	{
		UTextBlock* Block = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), WidgetName);
		Block->SetText(FText::FromString(Text));
		Block->SetColorAndOpacity(FSlateColor(Color));
		Block->SetFont(LoginWidgetMakeScriptFont(Size, Block->GetFont()));
		Block->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Block;
	}

	// LXJ-729: cScriptManager.cpp:2648 bShadow defaults FALSE; WT_STATIC applies #SHADOWCOLOR (10,10,10)
	// and #SHADOWTEXTXY (1,1) only when the script carries #SHADOW 1 (cScriptManager.cpp:3711-3715).
	// In the fixed login scripts the IDDlg.bin / IDDlg_N3.bin / ServerListDlg.bin title $STATIC carries
	// #SHADOW 1; their labels, pushup buttons and check box stay unshadowed. NumberPad.bin (LXJ-730) also
	// carries #SHADOW 1 on its title, notice static lines and digit/delete keys; its confirm key and
	// edit box carry no #SHADOW.
	void LoginWidgetApplyScriptShadow(UTextBlock* Block)
	{
		if (Block)
		{
			Block->SetShadowOffset(FVector2D(1.f, 1.f));
			Block->SetShadowColorAndOpacity(FLinearColor(10.f / 255.f, 10.f / 255.f, 10.f / 255.f, 1.f));
		}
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

	// LXJ-733: fixed #TEXTXY drawing semantics. cScriptManager.cpp:2618 initialises every control's
	// textXY to (5,6); WT_STATIC (cScriptManager.cpp:3702), WT_PUSHUPBUTTON (:3748) and WT_BUTTON
	// (:3794) then unconditionally call SetTextXY(textXY.x, textXY.y).  cStatic::SetRenderArea
	// (cStatic.cpp:169-199) and cButton::SetRenderArea (cButton.cpp:283-318) draw the text with its
	// left edge at abs.x + textXY.x when left aligned, its right edge at abs.x + width - textXY.x when
	// right aligned, horizontally centred (textXY.x ignored) when centred, and always with the top at
	// abs.y + textXY.y.  cEditBox (cEditBox.cpp:41 m_nAlign = TXT_LEFT) does not use textXY.
	// Official UMG path: UTextLayoutWidget::SetMargin (UMG/Public/Components/TextWidgetTypes.h:92)
	// for static text; UButtonSlot padding + alignment (Components/ButtonSlot.h:43/48/53) for the
	// caption of a UButton.  Align: 0 = left, 1 = right, 2 = centre (#TEXTALIGN in the script).
	void LoginWidgetApplyTextXY(UTextBlock* Block, int32 TextX, int32 TextY, int32 Align)
	{
		if (!Block)
		{
			return;
		}
		FMargin Margin;
		Margin.Top = static_cast<float>(TextY);
		if (Align == 0)
		{
			Margin.Left = static_cast<float>(TextX);
		}
		else if (Align == 1)
		{
			Margin.Right = static_cast<float>(TextX);
		}
		Block->SetMargin(Margin);
	}

	void LoginWidgetApplyButtonTextXY(UButton* Button, int32 TextX, int32 TextY, int32 Align)
	{
		if (!Button)
		{
			return;
		}
		UButtonSlot* ContentSlot = Cast<UButtonSlot>(Button->GetContentSlot());
		if (!ContentSlot)
		{
			return;
		}
		const float X = static_cast<float>(TextX);
		const float Y = static_cast<float>(TextY);
		// UButtonSlot defaults to HAlign_Center/VAlign_Center with Padding (4,2,4,2)
		// (ButtonSlot.cpp UButtonSlot ctor).  The script's caption top is abs.y + textXY.y, so the
		// slot fills the button width and pins the caption to the top with Padding.Top = textXY.y.
		ContentSlot->SetHorizontalAlignment(HAlign_Fill);
		ContentSlot->SetVerticalAlignment(VAlign_Top);
		if (Align == 0)
		{
			ContentSlot->SetPadding(FMargin(X, Y, 0.f, 0.f));
		}
		else if (Align == 1)
		{
			ContentSlot->SetPadding(FMargin(0.f, Y, X, 0.f));
		}
		else
		{
			ContentSlot->SetPadding(FMargin(0.f, Y, 0.f, 0.f));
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

	UButton* LoginWidgetMakeButton(UWidgetTree* Tree, UTexture2D* Atlas, const FString& Caption, float FontSize,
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
		// LXJ-737: the edit box carries no #FONTIDX -> default FONT0 face 2002_EYA, replaced by the
		// imported SimSun face like every other login text block.
		Style.TextStyle.Font = LoginWidgetMakeScriptFont(LoginWidgetFontPointsFromPx(11), Style.TextStyle.Font);
		Box->SetWidgetStyle(Style);
		Box->SetIsPassword(bSecret);
		return Box;
	}
}

namespace
{
	// LXJ-557: the second-password digit buffer lives at file scope (one login widget in the project).
	// Keeping it out of the UCLASS avoids a new UPROPERTY/member -> no UCLASS layout change -> Live
	// Coding only (the rolling hour already had 3 sanctioned UBT restarts for LXJ-555/556).
	FString& SecondPasswordCode()
	{
		static FString Code;
		return Code;
	}

	// LXJ-735: fixed source cNumberPadDialog.h L30 #define MAX_CIPHER 4; cNumberPadDialog.cpp
	// IncreaseUnit (L163-176) drops an extra key press once 4 digits are already entered.
	constexpr int32 SecondPasswordMaxDigits = 4;

	void SecondPasswordRefreshDisplay(ULXJLoginWidget* Owner)
	{
		if (UTextBlock* Display = Cast<UTextBlock>(Owner->GetWidgetFromName(TEXT("SecondPasswordDisplay"))))
		{
			Display->SetText(FText::FromString(FString::ChrN(SecondPasswordCode().Len(), TEXT('*'))));
		}
	}

	// LXJ-562 + LXJ-735: shared body for the ten UButton digit handlers (max 4 digits per the
	// fixed source MAX_CIPHER 4; masked display, length-only log).
	void SecondPasswordAppendDigit(ULXJLoginWidget* Owner, int32 Digit)
	{
		FString& Code = SecondPasswordCode();
		if (Code.Len() < SecondPasswordMaxDigits)
		{
			Code.AppendChar(static_cast<TCHAR>(TCHAR('0') + Digit));
		}
		SecondPasswordRefreshDisplay(Owner);
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: second password digit appended (len=%d)"), Code.Len());
	}

	bool IsSecondPasswordOpen(ULXJLoginWidget* Owner)
	{
		UWidget* Layer = Owner->GetWidgetFromName(TEXT("SecondPasswordSize"));
		return Layer && Layer->GetVisibility() != ESlateVisibility::Collapsed;
	}

	// LXJ-721 (P4-01): the 保存账号 checkbox remembers only the ACCOUNT NAME, now in the versioned
	// ULXJSettingsSaveGame slot (LXJOfflineSave). The pre-version LXJ-561 text file
	// Saved/LXJLoginAccount.txt is migrated once by LXJOfflineSave::LoadSettings. It never stores
	// the password or the second-password code.

	// LXJ-557 + LXJ-725: the second-password dialog now follows the fixed CN2025 NumberPad.bin
	// interface script (Assets/UI/login_ui/second_password_layout.json): window POINT 196x200,
	// centre anchor offset (0,-30).  The BASICIMAGE title strip 196x110 + the STATIC body image
	// 196x100 make a 210-high painted plate (10 px taller than the window rect), so the two
	// atlas pieces keep a 20 + 190 split.  Title POINT 15,3; EDITBOX 38,35,120x21 (yellow text);
	// keys 31/81/131 x 65/90/115 at 37x20; 0 key 31,140,86x20; 删除 131,140,37x20;
	// 确认 101,173,67x19; close 175,0,21x19; three centred notices (-390,215 / -390,250 /
	// -390,270 at 998x20, yellow prompt / green warnings 1266+1267).
	// LXJ-739: the static NumberPad.bin script lists the digits 7 8 9 / 4 5 6 / 1 2 3, but the
	// installed original client renders them at runtime in the order the owner screenshot 04
	// (Docs/reference/login_flow/04_second_password.png) shows: 4 2 3 / 5 8 1 / 9 7 6.
	// LXJ-562: the key caps are real UMG UButton.OnClicked buttons (ULXJPanelButton through
	// LoginWidgetMakeButton).  One Owner parameter is needed to AddDynamic the handlers.
	void BuildSecondPasswordLayer(UWidgetTree* Tree, UCanvasPanel* Root, UTexture2D* Atlas, ULXJLoginWidget* Owner)
	{
		USizeBox* Size = Tree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), FName(TEXT("SecondPasswordSize")));
		Size->SetWidthOverride(196.f);
		Size->SetHeightOverride(200.f);
		Size->SetVisibility(ESlateVisibility::Collapsed);
		if (UCanvasPanelSlot* Slot = Root->AddChildToCanvas(Size))
		{
			Slot->SetAnchors(FAnchors(0.5f, 0.5f));
			Slot->SetAlignment(FVector2D(0.5f, 0.5f));
			Slot->SetPosition(FVector2D(0.f, -30.f));
			Slot->SetSize(FVector2D(196.f, 200.f));
			Slot->SetAutoSize(false);
		}
		UCanvasPanel* Canvas = Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), FName(TEXT("SecondPasswordCanvas")));
		Canvas->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		Size->AddChild(Canvas);

		if (Atlas)
		{
			LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(Tree, Atlas,
				LoginWidgetNumberPadPlateRect, FName(TEXT("SecondPasswordPlate"))),
				0.f, 0.f, 196.f, 110.f);
			LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(Tree, Atlas,
				LoginWidgetNumberPadBodyRect, FName(TEXT("SecondPasswordBody"))),
				0.f, 110.f, 196.f, 100.f);
			LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(Tree, Atlas, LoginWidgetEditBoxRect,
				FName(TEXT("SecondPasswordBoxBack"))), 38.f, 35.f, 120.f, 21.f);
		}

		// LXJ-730: fixed NumberPad.bin text attributes: title/NUMBERPAD_STC_NOTICE/noticeLine1,2 are
		// #FONTIDX 2 (14 px) with #SHADOW 1 (10,10,10)/(1,1); the confirm key and the edit box carry
		// neither #FONTIDX nor #SHADOW (default 11 px); digit 0-9 and delete keys keep 11 px + #SHADOW 1.
		UTextBlock* Title = LoginWidgetMakeText(Tree, TEXT("二级密码"), LoginWidgetScriptWhite, LoginWidgetFontPointsFromPx(14),
			FName(TEXT("SecondPasswordTitleText")));
		Title->SetJustification(ETextJustify::Left);
		LoginWidgetApplyScriptShadow(Title);
		LoginWidgetApplyTextXY(Title, 0, 0, 0);
		LoginWidgetPlace(Canvas, Title, 15.f, 3.f, 120.f, 22.f);

		UTextBlock* Display = LoginWidgetMakeText(Tree, TEXT(""), FLinearColor(1.f, 1.f, 0.f, 1.f), LoginWidgetFontPointsFromPx(11),
			FName(TEXT("SecondPasswordDisplay")));
		Display->SetJustification(ETextJustify::Center);
		LoginWidgetPlace(Canvas, Display, 38.f, 35.f, 120.f, 21.f);

		// LXJ-726: fixed NumberPad.bin close key (175,0 21x19) has three atlas images and no
		// #BTNTEXT / text id, so it is a plain image button without a caption.
		UButton* CloseKey = Tree->ConstructWidget<UButton>(UButton::StaticClass(), FName(TEXT("SecondPasswordKeyClose")));
		LoginWidgetApplyButtonTextStyle(CloseKey, Atlas, LoginWidgetNumberPadCloseNormal, LoginWidgetNumberPadCloseOver,
			LoginWidgetNumberPadClosePress, LoginWidgetScriptWhite, LoginWidgetScriptWhite, LoginWidgetScriptWhite);
		CloseKey->SetVisibility(ESlateVisibility::Visible);
		CloseKey->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordCloseClicked);
		LoginWidgetPlace(Canvas, CloseKey, 175.f, 0.f, 21.f, 19.f);

		// LXJ-739: runtime key order of the installed original client (owner screenshot 04):
		// rows 4 2 3 / 5 8 1 / 9 7 6.  Positions stay fixed by cell (col x 31/81/131,
		// row y 65/90/115, key 37x20); only which digit sits in each cell differs from the
		// static script's declaration order 7 8 9 / 4 5 6 / 1 2 3.
		const int32 KeyDigits[3][3] = {{4, 2, 3}, {5, 8, 1}, {9, 7, 6}};
		for (int32 Row = 0; Row < 3; ++Row)
		{
			for (int32 Col = 0; Col < 3; ++Col)
			{
				const int32 Digit = KeyDigits[Row][Col];
				UButton* Key = LoginWidgetMakeButton(Tree, Atlas, FString::FromInt(Digit), LoginWidgetFontPointsFromPx(11), LoginWidgetScriptWhite,
					FName(*FString::Printf(TEXT("SecondPasswordKey%d"), Digit)),
					FName(*FString::Printf(TEXT("SecondPasswordDigit%dText"), Digit)), nullptr);
				// Fixed #BTNTEXT for digit ids: normal 255 255 255 / over 255 255 0 / press 255 255 0.
				LoginWidgetApplyButtonTextStyle(Key, Atlas, LoginWidgetNumberPadKeyNormal, LoginWidgetNumberPadKeyOver,
					LoginWidgetNumberPadKeyPress, LoginWidgetScriptColor(255, 255, 255),
					LoginWidgetScriptColor(255, 255, 0), LoginWidgetScriptColor(255, 255, 0));
				if (UTextBlock* DigitText = Cast<UTextBlock>(Key->GetContent()))
				{
					LoginWidgetApplyScriptShadow(DigitText);
				}
				LoginWidgetApplyButtonTextXY(Key, 0, 4, 2);
				Key->SetVisibility(ESlateVisibility::Visible);
				switch (Digit)
				{
				case 1: Key->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit1Clicked); break;
				case 2: Key->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit2Clicked); break;
				case 3: Key->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit3Clicked); break;
				case 4: Key->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit4Clicked); break;
				case 5: Key->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit5Clicked); break;
				case 6: Key->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit6Clicked); break;
				case 7: Key->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit7Clicked); break;
				case 8: Key->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit8Clicked); break;
				case 9: Key->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit9Clicked); break;
				default: break;
				}
				LoginWidgetPlace(Canvas, Key, 31.f + 50.f * Col, 65.f + 25.f * Row, 37.f, 20.f);
			}
		}

		UButton* ZeroKey = LoginWidgetMakeButton(Tree, Atlas, TEXT("0"), LoginWidgetFontPointsFromPx(11), LoginWidgetScriptWhite,
			FName(TEXT("SecondPasswordKey0")), FName(TEXT("SecondPasswordDigit0Text")), nullptr);
		// Fixed #BTNTEXT 97: normal 255 255 255 / over 255 255 0 / press 255 255 0; rect 86x20 uses the
		// wide 75x18 button image.
		LoginWidgetApplyButtonTextStyle(ZeroKey, Atlas, LoginWidgetServerButtonNormal, LoginWidgetServerButtonOver,
			LoginWidgetServerButtonPress, LoginWidgetScriptColor(255, 255, 255),
			LoginWidgetScriptColor(255, 255, 0), LoginWidgetScriptColor(255, 255, 0));
		if (UTextBlock* ZeroText = Cast<UTextBlock>(ZeroKey->GetContent()))
		{
			LoginWidgetApplyScriptShadow(ZeroText);
		}
		LoginWidgetApplyButtonTextXY(ZeroKey, 0, 4, 2);
		ZeroKey->SetVisibility(ESlateVisibility::Visible);
		ZeroKey->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDigit0Clicked);
		LoginWidgetPlace(Canvas, ZeroKey, 31.f, 140.f, 86.f, 20.f);

		UButton* DeleteKey = LoginWidgetMakeButton(Tree, Atlas, TEXT("删除"), LoginWidgetFontPointsFromPx(11), LoginWidgetScriptWhite,
			FName(TEXT("SecondPasswordKeyDelete")), FName(TEXT("SecondPasswordDeleteText")), nullptr);
		// Fixed #BTNTEXT 267: normal 255 255 255 / over 255 255 0 / press 255 255 0; small key image.
		LoginWidgetApplyButtonTextStyle(DeleteKey, Atlas, LoginWidgetNumberPadKeyNormal, LoginWidgetNumberPadKeyOver,
			LoginWidgetNumberPadKeyPress, LoginWidgetScriptColor(255, 255, 255),
			LoginWidgetScriptColor(255, 255, 0), LoginWidgetScriptColor(255, 255, 0));
		if (UTextBlock* DeleteText = Cast<UTextBlock>(DeleteKey->GetContent()))
		{
			LoginWidgetApplyScriptShadow(DeleteText);
		}
		LoginWidgetApplyButtonTextXY(DeleteKey, 0, 4, 2);
		DeleteKey->SetVisibility(ESlateVisibility::Visible);
		DeleteKey->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordDeleteClicked);
		LoginWidgetPlace(Canvas, DeleteKey, 131.f, 140.f, 37.f, 20.f);

		UButton* ConfirmKey = LoginWidgetMakeButton(Tree, Atlas, TEXT("确认"), LoginWidgetFontPointsFromPx(11), FLinearColor(1.f, 0.93f, 0.52f, 1.f),
			FName(TEXT("SecondPasswordKeyConfirm")), FName(TEXT("SecondPasswordConfirmText")), nullptr);
		// Fixed #BTNTEXT 221: normal 225 225 100 / over 255 255 0 / press 255 255 0; wide button image.
		LoginWidgetApplyButtonTextStyle(ConfirmKey, Atlas, LoginWidgetServerButtonNormal, LoginWidgetServerButtonOver,
			LoginWidgetServerButtonPress, LoginWidgetScriptColor(225, 225, 100),
			LoginWidgetScriptColor(255, 255, 0), LoginWidgetScriptColor(255, 255, 0));
		LoginWidgetApplyButtonTextXY(ConfirmKey, 0, 4, 2);
		ConfirmKey->SetVisibility(ESlateVisibility::Visible);
		ConfirmKey->OnClicked.AddDynamic(Owner, &ULXJLoginWidget::OnSecondPasswordConfirmClicked);
		LoginWidgetPlace(Canvas, ConfirmKey, 101.f, 173.f, 67.f, 19.f);

		// Three centred notices from fixed NumberPad.bin: NUMBERPAD_STC_NOTICE (-390,215,998x20,
		// yellow 255 255 0, the script leaves TEXT empty and the runtime writes the prompt string
		// which only the 2026 screenshot shows), noticeLine1 1266 (-390,250) and noticeLine2 1267
		// (-390,270, green 0 255 0), all font_index 2.
		UTextBlock* Prompt = LoginWidgetMakeText(Tree, TEXT("请输入二级密码。"), FLinearColor(1.f, 1.f, 0.f, 1.f), LoginWidgetFontPointsFromPx(14),
			FName(TEXT("SecondPasswordPromptText")));
		Prompt->SetJustification(ETextJustify::Center);
		LoginWidgetApplyScriptShadow(Prompt);
		LoginWidgetApplyTextXY(Prompt, 5, 6, 2);
		LoginWidgetPlace(Canvas, Prompt, -390.f, 215.f, 998.f, 20.f);
		UTextBlock* Warning1 = LoginWidgetMakeText(Tree, TEXT("二级密码仅用于游戏内，"), FLinearColor(0.f, 1.f, 0.f, 1.f), LoginWidgetFontPointsFromPx(14),
			FName(TEXT("SecondPasswordWarning1Text")));
		Warning1->SetJustification(ETextJustify::Center);
		LoginWidgetApplyScriptShadow(Warning1);
		LoginWidgetApplyTextXY(Warning1, 5, 6, 2);
		LoginWidgetPlace(Canvas, Warning1, -390.f, 250.f, 998.f, 20.f);
		UTextBlock* Warning2 = LoginWidgetMakeText(Tree, TEXT("官方不会以任何形式要求玩家在“任何网页”中输入二级密码！"),
			FLinearColor(0.f, 1.f, 0.f, 1.f), LoginWidgetFontPointsFromPx(14), FName(TEXT("SecondPasswordWarning2Text")));
		Warning2->SetJustification(ETextJustify::Center);
		LoginWidgetApplyScriptShadow(Warning2);
		LoginWidgetApplyTextXY(Warning2, 5, 6, 2);
		LoginWidgetPlace(Canvas, Warning2, -390.f, 270.f, 998.f, 20.f);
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
	// LXJ-557: a fresh PIE world starts with an empty second-password buffer.
	SecondPasswordCode().Reset();
	// LXJ-561: restore a remembered account name (never a password) into the login dialog.
	if (IdBox && SaveAccountCheck)
	{
		FString SavedAccount;
		bool bRemember = false;
		const LXJOfflineSave::EStatus Status = LXJOfflineSave::LoadSettings(SavedAccount, bRemember);
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] OFFLINE_SAVE: settings load status=%s slot=%s remember=%d len=%d"),
			LXJOfflineSave::StatusName(Status), *LXJOfflineSave::SettingsSlotName(),
			bRemember ? 1 : 0, SavedAccount.Len());
		if (bRemember && !SavedAccount.IsEmpty())
		{
			IdBox->SetText(FText::FromString(SavedAccount));
			SaveAccountCheck->SetIsChecked(true);
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: saved account restored (len=%d)"), SavedAccount.Len());
		}
	}
	// Keep the existing readback line (LXJ-497): checks/log scans look for LOGIN: HUD up.
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: HUD up (create-character entry points at the creation scene)"));
	// LXJ-718: the login scene is up; the offline front-end machine leaves Boot (or stays put on re-entry).
	if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer()))
	{
		Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::LoginSceneReady, TEXT("ULXJLoginWidget::NativeConstruct"));
	}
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
	// LXJ-777: 1:1 centred + wrapped (LoginWidgetMakeTiledBarImage).
	// LXJ-784: the bottom bar is the plain pattern bar tiled full-width + the publisher-logo bar
	// 1:1 centred on top (reference 01: logos 1:1; orig5: white logo columns 423..523 / 793..1034
	// = texture 214..315 / 585..826 + 208 and nothing left of x 423 — tiling the logo texture
	// itself wrapped the eyasoft tail onto screen x 0..10 as white fragments).
	if (UTexture2D* BarTopTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarTop.T_LoginBarTop")))
	{
		UImage* BarTop = LoginWidgetMakeTiledBarImage(WidgetTree, BarTopTexture, FName(TEXT("LoginBarTop")));
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarTop))
		{
			BarSlot->SetAnchors(FAnchors(0.5f, 0.f, 1.f, 0.f));
			// stretched X: Left is measured from the 0.5 anchor (0.5W - 1536 = one tile width left of
			// the centred 1024 px bar); Right = -2560 extends past the right edge so the wrap covers.
			BarSlot->SetOffsets(FMargin(-1536.f, 0.f, -2560.f, 128.f));
		}
	}
	if (UTexture2D* BarBottomTileTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarBottom.T_LoginBarBottom")))
	{
		UImage* BarBottomTile = LoginWidgetMakeTiledBarImage(WidgetTree, BarBottomTileTexture,
			FName(TEXT("LoginBarBottomTile")));
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarBottomTile))
		{
			BarSlot->SetAnchors(FAnchors(0.5f, 1.f, 1.f, 1.f));
			// non-stretched Y: Top=-128 (position delta above the bottom anchor), Bottom=128 (size).
			BarSlot->SetOffsets(FMargin(-1536.f, -128.f, -2560.f, 128.f));
		}
	}
	if (UTexture2D* BarBottomTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarBottomLogo.T_LoginBarBottomLogo")))
	{
		UImage* BarBottom = LoginWidgetMakeFullTextureImage(WidgetTree, BarBottomTexture,
			FName(TEXT("LoginBarBottom")), FVector2D(1024.f, 128.f));
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarBottom))
		{
			BarSlot->SetAnchors(FAnchors(0.5f, 1.f));
			BarSlot->SetAlignment(FVector2D(0.5f, 1.f));
			BarSlot->SetPosition(FVector2D(0.f, 0.f));
			BarSlot->SetSize(FVector2D(1024.f, 128.f));
			BarSlot->SetAutoSize(false);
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

	// LXJ-739 installed original client IDDlg_N3.bin: 196x150, #SCREENBASE 5 #WINDOWBASE 5
	// #OFFSET 0 -30.  Anchor 5 is the centre anchor: the dialog sits at viewport centre (0, -30).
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

	// LXJ-525: IDDlg_N3 #CAPTIONRECT 0 0 196 20 + #MOVEABLE 1: transparent visible hit target over the caption;
	// the UUserWidget NativeOnMouse* handlers (below) move the dialog slot while it is dragged.
	{
		UImage* DragHandle = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(),
			FName(TEXT("LoginDialogDrag")));
		DragHandle->SetBrush(FSlateColorBrush(FLinearColor::Transparent));
		DragHandle->SetVisibility(ESlateVisibility::Visible);
		LoginWidgetPlace(Canvas, DragHandle, 0.f, 0.f, 196.f, 20.f);
	}

	// Title $STATIC (15,3) #TEXT 170 = 连接, #FONTIDX 2 = 14px (LXJ-727), white with a (1,1) shadow.
	UTextBlock* Title = LoginWidgetMakeText(WidgetTree, TEXT("连接"), LoginWidgetScriptWhite,
		LoginWidgetFontPointsFromPx(14), FName(TEXT("LoginTitle")));
	LoginWidgetApplyScriptShadow(Title);
	Title->SetJustification(ETextJustify::Left);
	LoginWidgetApplyTextXY(Title, 0, 0, 0);
	LoginWidgetPlace(Canvas, Title, 15.f, 3.f, 180.f, 16.f);

	// LXJ-739 installed original client IDDlg_N3.bin: labels $STATIC (20,32,30,18) #TEXT 23 = 账号 and (20,60,30,18) #TEXT 24 = 密码;
	// LXJ-727: both carry #TEXTALIGN 1 (right) and no #FONTIDX (default FONT0 = 11px).
	UTextBlock* IdLabel = LoginWidgetMakeText(WidgetTree, TEXT("账号"), LoginWidgetScriptWhite,
		LoginWidgetFontPointsFromPx(11), FName(TEXT("LoginIdLabel")));
	IdLabel->SetJustification(ETextJustify::Right);
	LoginWidgetApplyTextXY(IdLabel, 5, 6, 1);
	LoginWidgetPlace(Canvas, IdLabel, 20.f, 32.f, 30.f, 18.f);

	UTextBlock* PasswordLabel = LoginWidgetMakeText(WidgetTree, TEXT("密码"), LoginWidgetScriptWhite,
		LoginWidgetFontPointsFromPx(11), FName(TEXT("LoginPasswordLabel")));
	PasswordLabel->SetJustification(ETextJustify::Right);
	LoginWidgetApplyTextXY(PasswordLabel, 5, 6, 1);
	LoginWidgetPlace(Canvas, PasswordLabel, 20.f, 60.f, 30.f, 18.f);

	// Edit boxes: IDDlg_N3 #POINT (58,31,120,21) MT_IDEDITBOX and (58,59,120,21) MT_PWDEDITBOX, both on atlas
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

	// LXJ-555: 保存账号 check box (IDDlg_N3 MT_CB_IDSAVE extra; #SETCHECK 0 = unchecked).
	// LXJ-739: the dialog body follows the installed original client's IDDlg_N3.bin, whose password
	// edit box is (58,59,120,21) (bottom 80), so the script's own checkbox (24,86,16,16) and label
	// (43,84,0,0 auto width; placed 43,84,90,18) sit in the free band below it.  RunPanelCheck
	// asserts both slots and no overlap.  The 18x18 cells come from T_LoginCheckbox (page 201 =
	// 2D/6.tif).  Toggling only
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
	// LXJ-727: IDDlg_N3 check box label has #FONTIDX 0 (11px), no text align override.
	UTextBlock* SaveAccountText = LoginWidgetMakeText(WidgetTree, TEXT("保存账号"), LoginWidgetScriptWhite,
		LoginWidgetFontPointsFromPx(11), FName(TEXT("LoginSaveAccountText")));
	SaveAccountText->SetJustification(ETextJustify::Left);
	LoginWidgetApplyTextXY(SaveAccountText, 5, 6, 0);
	LoginWidgetPlace(Canvas, SaveAccountText, 43.f, 84.f, 90.f, 18.f);

	// LXJ-555: two buttons above the dialog - 游戏官网 (MT_BTN_SITE, 25,-30,70,21) and 账号注册
	// (MT_BTN_REGIST, 102,-30,70,21).  70x21 atlas rects (700,692)-(770,713) / press (700,734)-(770,755).
	// LXJ-727: fixed #BTNTEXT 1198/1199 = 225,225,225 / 255,255,255 / 255,255,50, #FONTIDX default 11px.
	const FLinearColor TopButtonOverColor = LoginWidgetScriptColor(255, 255, 255);
	const FLinearColor TopButtonPressColor = LoginWidgetScriptColor(255, 255, 50);
	if (Atlas)
	{
		UTextBlock* SiteText = nullptr;
		UButton* SiteButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("游戏官网"),
			LoginWidgetFontPointsFromPx(11), LoginWidgetScriptInk,
			FName(TEXT("Button_Site")), FName(TEXT("SiteButtonText")), &SiteText);
		LoginWidgetApplyButtonTextStyle(SiteButton, Atlas, LoginWidgetTopButtonNormal, LoginWidgetTopButtonNormal,
			LoginWidgetTopButtonPress, LoginWidgetScriptInk, TopButtonOverColor, TopButtonPressColor);
		SiteButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnSiteClicked);
		LoginWidgetApplyButtonTextXY(SiteButton, 0, 4, 2);
		LoginWidgetPlace(Canvas, SiteButton, 25.f, -30.f, 70.f, 21.f);

		UTextBlock* RegisterText = nullptr;
		UButton* RegisterButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("账号注册"),
			LoginWidgetFontPointsFromPx(11), LoginWidgetScriptInk,
			FName(TEXT("Button_Register")), FName(TEXT("RegisterButtonText")), &RegisterText);
		LoginWidgetApplyButtonTextStyle(RegisterButton, Atlas, LoginWidgetTopButtonNormal, LoginWidgetTopButtonNormal,
			LoginWidgetTopButtonPress, LoginWidgetScriptInk, TopButtonOverColor, TopButtonPressColor);
		RegisterButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnRegisterClicked);
		LoginWidgetApplyButtonTextXY(RegisterButton, 0, 4, 2);
		LoginWidgetPlace(Canvas, RegisterButton, 102.f, -30.f, 70.f, 21.f);
	}

	// Buttons ($BTN): 登录 (25, MT_OKBTN) at (37,114,56,19), 取消 (224, MT_ENDBTN) at (107,114,56,19);
	// both 56x19 with the atlas normal/over/press rects (791,152..847,209) and text 225,225,225.
	// LXJ-727: installed original client IDDlg_N3.bin #BTNTEXT 25/224 = 225,225,225 / 255,255,255 /
	// 255,255,255.
	const FLinearColor OkButtonOverColor = LoginWidgetScriptColor(255, 255, 255);
	const FLinearColor OkButtonPressColor = LoginWidgetScriptColor(255, 255, 255);
	UTextBlock* LoginText = nullptr;
	LoginButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("登录"), LoginWidgetFontPointsFromPx(11), LoginWidgetScriptInk,
		FName(TEXT("Button_Login")), FName(TEXT("LoginButtonText")), &LoginText);
	LoginWidgetApplyButtonTextStyle(LoginButton, Atlas, LoginWidgetButtonNormal, LoginWidgetButtonOver,
		LoginWidgetButtonPress, LoginWidgetScriptInk, OkButtonOverColor, OkButtonPressColor);
	LoginButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnLoginClicked);
	// Fixed IDDlg: MT_OKBTN #BTNCLICKSOUND 53 = interface\IN_button_OK.wav.
	LoginSetButtonClickSound(LoginButton, TEXT("/Game/Replica/Audio/Loose/interface/in_button_ok.in_button_ok"));
	LoginWidgetApplyButtonTextXY(LoginButton, 11, 4, 2);
	LoginWidgetPlace(Canvas, LoginButton, 37.f, 114.f, 56.f, 19.f);

	UTextBlock* CancelText = nullptr;
	UButton* Cancel = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("取消"), LoginWidgetFontPointsFromPx(11), LoginWidgetScriptInk,
		FName(TEXT("Button_Cancel")), FName(TEXT("CancelButtonText")), &CancelText);
	LoginWidgetApplyButtonTextStyle(Cancel, Atlas, LoginWidgetButtonNormal, LoginWidgetButtonOver,
		LoginWidgetButtonPress, LoginWidgetScriptInk, OkButtonOverColor, OkButtonPressColor);
	Cancel->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnCancelClicked);
	// Fixed IDDlg: MT_ENDBTN #BTNCLICKSOUND 54 = interface\IN_button_Cancel.wav.
	LoginSetButtonClickSound(Cancel, TEXT("/Game/Replica/Audio/Loose/interface/in_button_cancel.in_button_cancel"));
	// LXJ-724: owner ruling 2026-12-30 - the original login cancel (MT_ENDBTN / MT_ExitBtnFunc) stays
	// disabled in the replica, like the original login screen.
	Cancel->SetIsEnabled(false);
	LoginWidgetApplyButtonTextXY(Cancel, 16, 4, 2);
	LoginWidgetPlace(Canvas, Cancel, 107.f, 114.f, 56.f, 19.f);

	// LXJ-556: the first login screen is the server list (owner screenshot 01); the connection dialog
	// above stays Collapsed until the server list's 连接 button is clicked.
	Box->SetVisibility(ESlateVisibility::Collapsed);
	BuildServerList(Root);
	BuildSecondPasswordLayer(WidgetTree, Root, Atlas, this);
}

void ULXJLoginWidget::BuildServerList(UCanvasPanel* Root)
{
	if (!Root || GetWidgetFromName(TEXT("ServerListSize")))
	{
		return;
	}

	// LXJ-556 + LXJ-725: the server list dialog now follows the fixed CN2025 ServerListDlg.bin
	// interface script (Assets/UI/login_ui/server_list_layout.json): window POINT 385,200 251x389,
	// centre anchored with offset (0,-50); title STATIC 15,3 (0,0 auto); LISTCTRL 30,30 200x350
	// with HEADHEIGHT 23 / BODYHEIGHT 25 and columns 65 (row number, ^e) + 120 (服务器名称,
	// 475).  Row numbers and names are runtime data; the four samples are the screenshot list.
	// 连接 40,350 75x19 (472); 退出 140,350 75x19 (473).
	USizeBox* Size = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), FName(TEXT("ServerListSize")));
	Size->SetWidthOverride(251.f);
	Size->SetHeightOverride(389.f);
	Size->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	if (UCanvasPanelSlot* LayerSlot = Root->AddChildToCanvas(Size))
	{
		LayerSlot->SetAnchors(FAnchors(0.5f, 0.5f));
		LayerSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		LayerSlot->SetPosition(FVector2D(0.f, -50.f));
		LayerSlot->SetSize(FVector2D(251.f, 389.f));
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
		// LXJ-726: fixed ServerListDlg.bin #BASICIMAGE (0,253,0)-(504,389) is one 251x389 atlas
		// image (LXJ-725 had approximated it with the 196x150 dialog plate in two stretched pieces).
		LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(WidgetTree, Atlas,
			LoginWidgetServerListPlateRect, FName(TEXT("ServerListPlate"))),
			0.f, 0.f, 251.f, 389.f);
	}

	// LXJ-731: fixed ServerListDlg.bin title $STATIC carries #FONTIDX 2 (14 px), #SHADOW 1 with
	// #SHADOWCOLOR 10 10 10 / #SHADOWTEXTXY 1 1, #FGCOLOR 255 255 255 and no #TEXTALIGN (default left).
	// The earlier 15 was the raw FONTIDX passed as Slate points (20 px); 14 px = 10.5 pt.
	UTextBlock* Title = LoginWidgetMakeText(WidgetTree, TEXT("服务器列表"), LoginWidgetScriptWhite,
		LoginWidgetFontPointsFromPx(14), FName(TEXT("ServerListTitleText")));
	LoginWidgetApplyScriptShadow(Title);
	Title->SetJustification(ETextJustify::Left);
	LoginWidgetApplyTextXY(Title, 0, 0, 0);
	LoginWidgetPlace(Canvas, Title, 15.f, 3.f, 180.f, 26.f);

	// LXJ-726: the LISTCTRL header is the fixed #HEADIMAGE (0,484,580,684,600) = atlas
	// (484,580)-(684,600) 200x20 (LXJ-725 mis-read the leading image index as part of the rect).
	if (Atlas)
	{
		LoginWidgetPlace(Canvas, LoginWidgetMakeAtlasImage(WidgetTree, Atlas,
			LoginWidgetServerListHeadRect, FName(TEXT("ServerListHead"))),
			30.f, 30.f, 200.f, 20.f);
	}

	// LXJ-734: fixed CN2025 cListCtrl drawing.  cListCtrl.cpp:18 SetRect(&m_textRelRect, 3, 4, 0, 0);
	// cListCtrl.cpp:103-116 draws the column headers at left = abs.x + textRel.left, top = abs.y +
	// textRel.top and advances left by pColumnSize[l]; with the LISTCTRL rect at (30,30) and columns
	// 65 + 120 (script #INSERTCOLUMN) that is column 0 at x=33 and column 1 (服务器名称) at x=98, top y=34.
	// cListCtrl.cpp:126-133 draws row i at top = abs.y + headHeight(23) + textRel.top(4) + bodyHeight(25)*i
	// = 57 + 25*i.  The script carries no #FONTIDX (cScriptManager.cpp:2619 defaults fontIdx 0,
	// cWindow.cpp:18 m_wFontIdx=0) -> FONT0, lfHeight -11 (cWindowManager.cpp:205/221-222) = 8.25 pt.
	// No #SHADOW in the source drawing path and no #TEXTALIGN -> left aligned.
	UTextBlock* HeaderText = LoginWidgetMakeText(WidgetTree, TEXT("服务器名称"), LoginWidgetScriptWhite,
		LoginWidgetFontPointsFromPx(11),
		FName(TEXT("ServerListHeaderText")));
	HeaderText->SetJustification(ETextJustify::Left);
	LoginWidgetApplyTextXY(HeaderText, 0, 0, 0);
	LoginWidgetPlace(Canvas, HeaderText, 98.f, 34.f, 120.f, 23.f);

	const TCHAR* Numbers[4] = {TEXT("1"), TEXT("2"), TEXT("3"), TEXT("4")};
	const TCHAR* Names[4] = {TEXT("剑啸苍穹(新服)"), TEXT("群雄逐鹿"), TEXT("金戈铁马"), TEXT("卧虎藏龙")};
	for (int32 Row = 0; Row < 4; ++Row)
	{
		const float Top = 57.f + 25.f * Row;
		const FLinearColor RowColor = LoginWidgetServerRowColor(Row == SelectedServerIndex);
		UTextBlock* NumberText = LoginWidgetMakeText(WidgetTree, Numbers[Row], RowColor,
			LoginWidgetFontPointsFromPx(11),
			FName(*FString::Printf(TEXT("ServerRow%dNumber"), Row)));
		NumberText->SetJustification(ETextJustify::Left);
		LoginWidgetApplyTextXY(NumberText, 0, 0, 0);
		LoginWidgetPlace(Canvas, NumberText, 33.f, Top, 65.f, 25.f);

		UTextBlock* NameText = LoginWidgetMakeText(WidgetTree, Names[Row], RowColor,
			LoginWidgetFontPointsFromPx(11),
			FName(*FString::Printf(TEXT("ServerRow%dName"), Row)));
		NameText->SetJustification(ETextJustify::Left);
		LoginWidgetApplyTextXY(NameText, 0, 0, 0);
		LoginWidgetPlace(Canvas, NameText, 98.f, Top, 120.f, 25.f);

		// Transparent row hit target on top of the number/name texts (they are SelfHitTestInvisible).
		UButton* RowButton = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(),
			FName(*FString::Printf(TEXT("ServerRow%dButton"), Row)));
		FButtonStyle RowStyle = FButtonStyle::GetDefault();
		RowStyle.SetNormal(FSlateColorBrush(FLinearColor::Transparent));
		// Fixed #LISTOVERIMAGE (0,1016,257,1017,267) = atlas (1016,257)-(1017,267), a 1x10 strip
		// stretched over the 200x25 row by the row button brush.
		if (Atlas)
		{
			const FSlateBrush RowOver = LoginWidgetMakeAtlasBrush(Atlas, LoginWidgetServerListOverRect);
			RowStyle.SetHovered(RowOver);
			RowStyle.SetPressed(RowOver);
		}
		else
		{
			RowStyle.SetHovered(FSlateColorBrush(FLinearColor(1.f, 1.f, 1.f, 0.08f)));
			RowStyle.SetPressed(FSlateColorBrush(FLinearColor(1.f, 1.f, 1.f, 0.16f)));
		}
		RowStyle.SetDisabled(FSlateColorBrush(FLinearColor::Transparent));
		RowButton->SetStyle(RowStyle);
		RowButton->SetVisibility(ESlateVisibility::Visible);
		// LXJ-734: the hit target stays on the row band of cListCtrl::PtIdxInRow
		// (cListCtrl.cpp:215-227: abs.y+headHeight < y < abs.y+headHeight+(i+1)*bodyHeight), i.e.
		// y 53..78 for row 0.  Only the text rect carries the additional textRel.top (4) offset.
		LoginWidgetPlace(Canvas, RowButton, 30.f, 53.f + 25.f * Row, 200.f, 25.f);
		switch (Row)
		{
		case 0: RowButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerRow0Clicked); break;
		case 1: RowButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerRow1Clicked); break;
		case 2: RowButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerRow2Clicked); break;
		default: RowButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerRow3Clicked); break;
		}
	}

	UTextBlock* ConnectText = nullptr;
	// LXJ-731: fixed #TEXTALIGN 2 (centre, set by LoginWidgetMakeButton), no #FONTIDX -> default
	// FONT0 = 11 px, no #SHADOW; colours come from #BTNTEXT below.
	UButton* ConnectButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("连接"), LoginWidgetFontPointsFromPx(11),
		FLinearColor(1.f, 0.93f, 0.52f, 1.f), FName(TEXT("Button_ServerConnect")),
		FName(TEXT("ServerConnectText")), &ConnectText);
	// Fixed #BTNTEXT 472: normal 255 255 220 / over 255 255 150 / press 255 255 0.
	LoginWidgetApplyButtonTextStyle(ConnectButton, Atlas, LoginWidgetServerButtonNormal,
		LoginWidgetServerButtonOver, LoginWidgetServerButtonPress,
		LoginWidgetScriptColor(255, 255, 220), LoginWidgetScriptColor(255, 255, 150),
		LoginWidgetScriptColor(255, 255, 0));
	LoginSetButtonClickSound(ConnectButton, TEXT("/Game/Replica/Audio/Loose/interface/in_button_ok.in_button_ok"));
	ConnectButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerConnectClicked);
	LoginWidgetApplyButtonTextXY(ConnectButton, 0, 4, 2);
	LoginWidgetPlace(Canvas, ConnectButton, 40.f, 350.f, 75.f, 19.f);

	UTextBlock* ExitText = nullptr;
	UButton* ExitButton = LoginWidgetMakeButton(WidgetTree, Atlas, TEXT("退出"), LoginWidgetFontPointsFromPx(11),
		FLinearColor(1.f, 1.f, 1.f, 1.f), FName(TEXT("Button_ServerExit")),
		FName(TEXT("ServerExitText")), &ExitText);
	// Fixed #BTNTEXT 473: normal 225 225 225 / over 255 255 150 / press 255 255 0.
	LoginWidgetApplyButtonTextStyle(ExitButton, Atlas, LoginWidgetServerButtonNormal,
		LoginWidgetServerButtonOver, LoginWidgetServerButtonPress,
		LoginWidgetScriptColor(225, 225, 225), LoginWidgetScriptColor(255, 255, 150),
		LoginWidgetScriptColor(255, 255, 0));
	LoginSetButtonClickSound(ExitButton, TEXT("/Game/Replica/Audio/Loose/interface/in_button_cancel.in_button_cancel"));
	ExitButton->OnClicked.AddDynamic(this, &ULXJLoginWidget::OnServerExitClicked);
	LoginWidgetApplyButtonTextXY(ExitButton, 0, 4, 2);
	LoginWidgetPlace(Canvas, ExitButton, 140.f, 350.f, 75.f, 19.f);
}

void ULXJLoginWidget::SelectServer(int32 Index)
{
	if (Index < 0 || Index > 3)
	{
		return;
	}
	if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer()))
	{
		Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::ServerSelected, TEXT("ULXJLoginWidget::SelectServer"));
	}
	SelectedServerIndex = Index;
	for (int32 Row = 0; Row < 4; ++Row)
	{
		const FLinearColor RowColor = LoginWidgetServerRowColor(Row == Index);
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
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	if (!Flow || !Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::ServerConnectRequested, TEXT("ULXJLoginWidget::OnServerConnectClicked")))
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: server connect ignored (offline front-end state)"));
		return;
	}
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
	// LXJ-561: the server-list 退出 button really ends the game session (official QuitGame; in PIE
	// this stops the PIE world only, the editor stays open).
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: server list exit clicked -> QuitGame"));
	UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false);
}

void ULXJLoginWidget::OnLoginClicked()
{
	// LXJ-718: the login button is the LoginSubmitted event of the offline front-end machine.
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	if (!Flow || !Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::LoginSubmitted, TEXT("ULXJLoginWidget::OnLoginClicked")))
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: login ignored (offline front-end state)"));
		return;
	}
	// LXJ-561: on login remember the account NAME if 保存账号 is checked.  (No password is stored.)
	const FString Account = IdBox ? IdBox->GetText().ToString() : FString();
	if (SaveAccountCheck && SaveAccountCheck->IsChecked())
	{
		if (!Account.IsEmpty())
		{
			const LXJOfflineSave::EStatus Status = LXJOfflineSave::SaveSettings(Account, true);
			const bool bSaved = Status == LXJOfflineSave::EStatus::Ok;
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] OFFLINE_SAVE: settings save account status=%s slot=%s remember=1 len=%d"),
				LXJOfflineSave::StatusName(Status), *LXJOfflineSave::SettingsSlotName(), Account.Len());
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: saved account on login = %d (len=%d)"),
				bSaved ? 1 : 0, Account.Len());
		}
	}
	else if (SaveAccountCheck)
	{
		const bool bRemoved = LXJOfflineSave::ClearSettings();
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] OFFLINE_SAVE: settings cleared on login (unchecked) removed=%d"),
			bRemoved ? 1 : 0);
	}
	// LXJ-557: the login button now opens the second-password dialog (owner screenshot 04).  The
	// StartCharMake route moved to the second password's 确认 with a non-empty code; credentials are
	// still not validated or sent (no account/second-password service in the project).
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: button login -> second password"));
	SecondPasswordCode().Reset();
	if (UWidget* Login = GetWidgetFromName(TEXT("LoginDialogSize")))
	{
		Login->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (UWidget* Second = GetWidgetFromName(TEXT("SecondPasswordSize")))
	{
		Second->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	}
	SecondPasswordRefreshDisplay(this);
}

void ULXJLoginWidget::OnCancelClicked()
{
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: button cancel ignored (no exit flow)"));
}

// LXJ-555: IDDlg_N3 adds MT_BTN_SITE 游戏官网 / MT_BTN_REGIST 账号注册 (both #FUNC MT_BtnCNFunc) and
// MT_CB_IDSAVE 保存账号 (#FUNC MT_CheckBoxIDSaveFunc).  LXJ-561: the two URLs below are the links
// of the official public launcher page (launcher1 nav, mirrored at Docs/launcher_preview/board/
// index.html, fetched 2026-12-26) - 进入官网 and 注册账号.  The original client function body is
// still not recovered; these are the official site's own targets.
void ULXJLoginWidget::OnSiteClicked()
{
	const FString Url(TEXT("https://mx.moyoi.cn/index.html"));
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: button site clicked -> %s"), *Url);
	UKismetSystemLibrary::LaunchURL(Url);
}

void ULXJLoginWidget::OnRegisterClicked()
{
	const FString Url(TEXT("http://passport.moyoi.com/reg.ftl"));
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: button register clicked -> %s"), *Url);
	UKismetSystemLibrary::LaunchURL(Url);
}

void ULXJLoginWidget::OnSaveAccountChanged(bool bIsChecked)
{
	// LXJ-721: persist / clear the remembered account NAME in the versioned settings save (account only, no password).
	if (bIsChecked)
	{
		const FString Account = IdBox ? IdBox->GetText().ToString() : FString();
		if (!Account.IsEmpty())
		{
			const LXJOfflineSave::EStatus Status = LXJOfflineSave::SaveSettings(Account, true);
			const bool bSaved = Status == LXJOfflineSave::EStatus::Ok;
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] OFFLINE_SAVE: settings save account status=%s slot=%s remember=1 len=%d"),
				LXJOfflineSave::StatusName(Status), *LXJOfflineSave::SettingsSlotName(), Account.Len());
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: save account checkbox = 1 (persisted=%d, len=%d)"),
				bSaved ? 1 : 0, Account.Len());
		}
		else
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: save account checkbox = 1 (empty account, not written)"));
		}
	}
	else
	{
		const bool bDeleted = LXJOfflineSave::ClearSettings();
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] OFFLINE_SAVE: settings cleared (checkbox unchecked) removed=%d"),
			bDeleted ? 1 : 0);
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: save account checkbox = 0 (saved account deleted=%d)"),
			bDeleted ? 1 : 0);
	}
}

// LXJ-562: second-password keypad handlers.  They are bound with UButton::OnClicked.AddDynamic and
// replace the former UImage hit regions in NativeOnMouseButtonDown (LXJ-557).
void ULXJLoginWidget::OnSecondPasswordDigit0Clicked() { SecondPasswordAppendDigit(this, 0); }
void ULXJLoginWidget::OnSecondPasswordDigit1Clicked() { SecondPasswordAppendDigit(this, 1); }
void ULXJLoginWidget::OnSecondPasswordDigit2Clicked() { SecondPasswordAppendDigit(this, 2); }
void ULXJLoginWidget::OnSecondPasswordDigit3Clicked() { SecondPasswordAppendDigit(this, 3); }
void ULXJLoginWidget::OnSecondPasswordDigit4Clicked() { SecondPasswordAppendDigit(this, 4); }
void ULXJLoginWidget::OnSecondPasswordDigit5Clicked() { SecondPasswordAppendDigit(this, 5); }
void ULXJLoginWidget::OnSecondPasswordDigit6Clicked() { SecondPasswordAppendDigit(this, 6); }
void ULXJLoginWidget::OnSecondPasswordDigit7Clicked() { SecondPasswordAppendDigit(this, 7); }
void ULXJLoginWidget::OnSecondPasswordDigit8Clicked() { SecondPasswordAppendDigit(this, 8); }
void ULXJLoginWidget::OnSecondPasswordDigit9Clicked() { SecondPasswordAppendDigit(this, 9); }

void ULXJLoginWidget::OnSecondPasswordDeleteClicked()
{
	FString& Code = SecondPasswordCode();
	if (Code.Len() > 0)
	{
		Code.LeftChopInline(1);
	}
	SecondPasswordRefreshDisplay(this);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: second password delete (len=%d)"), Code.Len());
}

void ULXJLoginWidget::OnSecondPasswordConfirmClicked()
{
	if (SecondPasswordCode().IsEmpty())
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: second password confirm blocked (empty)"));
		return;
	}
	const int32 Length = SecondPasswordCode().Len();
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	if (Flow)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: second password confirm -> %s (len=%d roster=%d)"),
			Flow->GetCharacterCount() > 0 ? TEXT("character select") : TEXT("character creation"),
			Length, Flow->GetCharacterCount());
		Flow->ContinueAfterLogin();
	}
	else
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: second password confirm blocked (no flow subsystem)"));
	}
}

void ULXJLoginWidget::OnSecondPasswordCloseClicked()
{
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	if (!Flow || !Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::SecondPasswordClosed, TEXT("ULXJLoginWidget::OnSecondPasswordCloseClicked")))
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: second password close ignored (offline front-end state)"));
		return;
	}
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] LOGIN: second password close -> login dialog"));
	SecondPasswordCode().Reset();
	if (UWidget* Second = GetWidgetFromName(TEXT("SecondPasswordSize")))
	{
		Second->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (UWidget* Login = GetWidgetFromName(TEXT("LoginDialogSize")))
	{
		Login->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	}
	SecondPasswordRefreshDisplay(this);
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

	// LXJ-727: fixed CN2025 IDDlg FONTIDX -> pixel height -> Slate points (see LoginWidgetFontPointsFromPx).
	auto CheckFontPoints = [&Find, &Check](const TCHAR* WidgetName, float ExpectedPoints)
	{
		const UTextBlock* Block = Cast<UTextBlock>(Find(WidgetName));
		Check(Block != nullptr, FString::Printf(TEXT("%s missing (font)"), WidgetName));
		if (Block)
		{
			Check(FMath::IsNearlyEqual(Block->GetFont().Size, ExpectedPoints, 0.01f),
				FString::Printf(TEXT("%s font %.3fpt != %.3fpt"), WidgetName, Block->GetFont().Size, ExpectedPoints));
			// LXJ-737: every login text block must carry the imported script face (SimSun substitute).
			const UObject* ScriptFont = LoginWidgetScriptFontObject();
			Check(ScriptFont != nullptr && Block->GetFont().FontObject == ScriptFont,
				FString::Printf(TEXT("%s font object %s != T_LoginScriptFont_Font (LXJ-737 SimSun)"),
					WidgetName, *GetNameSafe(Block->GetFont().FontObject)));
		}
	};
	auto CheckTextJustify = [&Find, &Check](const TCHAR* WidgetName, ETextJustify::Type Expected)
	{
		const UTextBlock* Block = Cast<UTextBlock>(Find(WidgetName));
		// UTextLayoutWidget::Justification (TextWidgetTypes.h:136) is a protected UPROPERTY; read it
		// through UObject reflection because UTextBlock exposes only SetJustification.
		const FByteProperty* JustificationProperty = CastField<FByteProperty>(
			FindFProperty<FProperty>(UTextLayoutWidget::StaticClass(), TEXT("Justification")));
		Check(Block != nullptr && JustificationProperty != nullptr
				&& JustificationProperty->GetPropertyValue_InContainer(Block) == static_cast<uint8>(Expected),
			FString::Printf(TEXT("%s justification != %d"), WidgetName, static_cast<int32>(Expected)));
	};
	// LXJ-733: fixed #TEXTXY semantics read back from Slate.  Static text: STextBlock::GetMargin()
	// (Slate/Public/Widgets/Text/STextBlock.h:311) must equal the margin derived from the fixed
	// cStatic::SetRenderArea (cStatic.cpp:169-199) / cButton::SetRenderArea (cButton.cpp:283-318)
	// formula: top = textXY.y; left-aligned left = textXY.x; right-aligned right = textXY.x;
	// centred ignores textXY.x.
	auto CheckTextMargin = [&Find, &Check](const TCHAR* WidgetName, float Left, float Top, float Right, float Bottom)
	{
		const UTextBlock* Block = Cast<UTextBlock>(Find(WidgetName));
		Check(Block != nullptr, FString::Printf(TEXT("%s missing (textXY margin)"), WidgetName));
		if (!Block)
		{
			return;
		}
		const TSharedPtr<STextBlock> SlateBlock = StaticCastSharedPtr<STextBlock>(Block->GetCachedWidget());
		Check(SlateBlock.IsValid(), FString::Printf(TEXT("%s has no Slate STextBlock for textXY margin read-back"), WidgetName));
		if (!SlateBlock.IsValid())
		{
			return;
		}
		const FMargin Actual = SlateBlock->GetMargin();
		Check(FMath::IsNearlyEqual(Actual.Left, Left, 0.01f) && FMath::IsNearlyEqual(Actual.Top, Top, 0.01f) &&
			FMath::IsNearlyEqual(Actual.Right, Right, 0.01f) && FMath::IsNearlyEqual(Actual.Bottom, Bottom, 0.01f),
			FString::Printf(TEXT("%s textXY margin (%.2f,%.2f,%.2f,%.2f) != (%.2f,%.2f,%.2f,%.2f)"),
				WidgetName, Actual.Left, Actual.Top, Actual.Right, Actual.Bottom, Left, Top, Right, Bottom));
	};
	// LXJ-733: button caption placement read back from UButtonSlot (ButtonSlot.h:40/45/50).  The
	// centered fixed buttons use textXY.y for the top and ignore textXY.x, so the slot is
	// HAlign_Fill + VAlign_Top with Padding (0, textXY.y, 0, 0).
	auto CheckButtonTextSlot = [&Find, &Check](const TCHAR* ButtonName, float Left, float Top, float Right)
	{
		const UButton* Button = Cast<UButton>(Find(ButtonName));
		Check(Button != nullptr, FString::Printf(TEXT("%s missing (button textXY slot)"), ButtonName));
		if (!Button)
		{
			return;
		}
		const UButtonSlot* ContentSlot = Cast<UButtonSlot>(Button->GetContentSlot());
		Check(ContentSlot != nullptr, FString::Printf(TEXT("%s content slot is not a UButtonSlot"), ButtonName));
		if (!ContentSlot)
		{
			return;
		}
		const FMargin Padding = ContentSlot->GetPadding();
		Check(ContentSlot->GetHorizontalAlignment() == HAlign_Fill && ContentSlot->GetVerticalAlignment() == VAlign_Top,
			FString::Printf(TEXT("%s button slot alignment != HAlign_Fill/VAlign_Top"), ButtonName));
		Check(FMath::IsNearlyEqual(Padding.Left, Left, 0.01f) && FMath::IsNearlyEqual(Padding.Top, Top, 0.01f) &&
			FMath::IsNearlyEqual(Padding.Right, Right, 0.01f) && FMath::IsNearlyEqual(Padding.Bottom, 0.f, 0.01f),
			FString::Printf(TEXT("%s button slot padding (%.2f,%.2f,%.2f,%.2f) != (%.2f,%.2f,%.2f,0)"),
				ButtonName, Padding.Left, Padding.Top, Padding.Right, Padding.Bottom, Left, Top, Right));
	};
	// LXJ-730: read back the script shadow (#SHADOW 1 -> offset (1,1), colour (10,10,10)/255, alpha 1;
	// no #SHADOW -> UTextBlock's default transparent shadow colour, TextBlock.cpp:27-29).
	auto CheckShadow = [&Find, &Check](const TCHAR* WidgetName, bool bExpected)
	{
		const UTextBlock* Block = Cast<UTextBlock>(Find(WidgetName));
		Check(Block != nullptr, FString::Printf(TEXT("%s missing (shadow)"), WidgetName));
		if (!Block)
		{
			return;
		}
		const FLinearColor ShadowColor = Block->GetShadowColorAndOpacity();
		const FVector2D ShadowOffset = Block->GetShadowOffset();
		if (!bExpected)
		{
			Check(ShadowColor.A <= 0.001f,
				FString::Printf(TEXT("%s shadow alpha %.3f != 0 (expected no shadow)"), WidgetName, ShadowColor.A));
			return;
		}
		Check(FMath::IsNearlyEqual(ShadowOffset.X, 1.0, 0.001) && FMath::IsNearlyEqual(ShadowOffset.Y, 1.0, 0.001),
			FString::Printf(TEXT("%s shadow offset (%.2f,%.2f) != (1,1)"), WidgetName, ShadowOffset.X, ShadowOffset.Y));
		const float ShadowLevel = 10.f / 255.f;
		Check(FMath::IsNearlyEqual(ShadowColor.A, 1.f, 0.001f)
				&& FMath::IsNearlyEqual(ShadowColor.R, ShadowLevel, 0.001f)
				&& FMath::IsNearlyEqual(ShadowColor.G, ShadowLevel, 0.001f)
				&& FMath::IsNearlyEqual(ShadowColor.B, ShadowLevel, 0.001f),
			FString::Printf(TEXT("%s shadow colour (%.3f,%.3f,%.3f,%.3f) != (10,10,10)/255 alpha 1"),
				WidgetName, ShadowColor.R, ShadowColor.G, ShadowColor.B, ShadowColor.A));
	};
	CheckFontPoints(TEXT("LoginTitle"), LoginWidgetFontPointsFromPx(14));
	CheckFontPoints(TEXT("LoginIdLabel"), LoginWidgetFontPointsFromPx(11));
	CheckFontPoints(TEXT("LoginPasswordLabel"), LoginWidgetFontPointsFromPx(11));
	CheckFontPoints(TEXT("LoginSaveAccountText"), LoginWidgetFontPointsFromPx(11));
	CheckFontPoints(TEXT("LoginButtonText"), LoginWidgetFontPointsFromPx(11));
	CheckFontPoints(TEXT("CancelButtonText"), LoginWidgetFontPointsFromPx(11));
	CheckFontPoints(TEXT("SiteButtonText"), LoginWidgetFontPointsFromPx(11));
	CheckFontPoints(TEXT("RegisterButtonText"), LoginWidgetFontPointsFromPx(11));
	// LXJ-731: fixed statement colour read-back. #FGCOLOR on a $STATIC / checkbox label sets the
	// UTextBlock colour directly; pushup button labels use FSlateColor::UseForeground() and take the
	// active #BTNTEXT colour from the button style (asserted with CheckButtonState above).
	auto CheckTextColor = [&Find, &Check](const TCHAR* WidgetName, int32 R, int32 G, int32 B)
	{
		const UTextBlock* Block = Cast<UTextBlock>(Find(WidgetName));
		Check(Block != nullptr, FString::Printf(TEXT("%s missing (colour)"), WidgetName));
		if (Block)
		{
			const FLinearColor Actual = Block->GetColorAndOpacity().GetSpecifiedColor();
			Check(Actual.Equals(LoginWidgetScriptColor(R, G, B), 0.002f),
				FString::Printf(TEXT("%s colour (%d,%d,%d)/255 != (%d,%d,%d)/255"), WidgetName,
					FMath::RoundToInt(Actual.R * 255.f), FMath::RoundToInt(Actual.G * 255.f),
					FMath::RoundToInt(Actual.B * 255.f), R, G, B));
		}
	};
	// LXJ-731: fixed IDDlg.bin / IDDlg_N3.bin text attributes: title $STATIC #FONTIDX 2 (14 px),
	// #SHADOW 1, #FGCOLOR 255 255 255; the two labels and the 保存账号 label #FGCOLOR 255 255 255
	// with no #SHADOW; every pushup button has #TEXTALIGN 2 (centre) and no #SHADOW.
	CheckShadow(TEXT("LoginTitle"), true);
	CheckTextColor(TEXT("LoginTitle"), 255, 255, 255);
	CheckTextColor(TEXT("LoginIdLabel"), 255, 255, 255);
	CheckTextColor(TEXT("LoginPasswordLabel"), 255, 255, 255);
	for (const TCHAR* NoShadowName : {TEXT("LoginIdLabel"), TEXT("LoginPasswordLabel"),
		TEXT("LoginSaveAccountText"), TEXT("LoginButtonText"), TEXT("CancelButtonText"),
		TEXT("SiteButtonText"), TEXT("RegisterButtonText")})
	{
		CheckShadow(NoShadowName, false);
	}
	CheckTextColor(TEXT("LoginSaveAccountText"), 255, 255, 255);
	CheckTextJustify(TEXT("LoginButtonText"), ETextJustify::Center);
	CheckTextJustify(TEXT("CancelButtonText"), ETextJustify::Center);
	CheckTextJustify(TEXT("SiteButtonText"), ETextJustify::Center);
	CheckTextJustify(TEXT("RegisterButtonText"), ETextJustify::Center);
	CheckTextJustify(TEXT("LoginTitle"), ETextJustify::Left);
	CheckTextJustify(TEXT("LoginIdLabel"), ETextJustify::Right);
	CheckTextJustify(TEXT("LoginPasswordLabel"), ETextJustify::Right);
	CheckTextJustify(TEXT("LoginSaveAccountText"), ETextJustify::Left);
	// LXJ-733: fixed #TEXTXY read-back for static text (STextBlock::GetMargin) and button captions
	// (UButtonSlot padding/alignment).  Values from the fixed script decode (see the task card):
	// titles (0,0) left; login labels (5,6) right; save-account label (5,6) left; NumberPad notices
	// (5,6) centre; button captions (0,4)/(11,4)/(16,4) centre -> top padding 4.
	CheckTextMargin(TEXT("LoginTitle"), 0.f, 0.f, 0.f, 0.f);
	CheckTextMargin(TEXT("SecondPasswordTitleText"), 0.f, 0.f, 0.f, 0.f);
	CheckTextMargin(TEXT("ServerListTitleText"), 0.f, 0.f, 0.f, 0.f);
	CheckTextMargin(TEXT("LoginIdLabel"), 0.f, 6.f, 5.f, 0.f);
	CheckTextMargin(TEXT("LoginPasswordLabel"), 0.f, 6.f, 5.f, 0.f);
	CheckTextMargin(TEXT("LoginSaveAccountText"), 5.f, 6.f, 0.f, 0.f);
	CheckTextMargin(TEXT("SecondPasswordPromptText"), 0.f, 6.f, 0.f, 0.f);
	CheckTextMargin(TEXT("SecondPasswordWarning1Text"), 0.f, 6.f, 0.f, 0.f);
	CheckTextMargin(TEXT("SecondPasswordWarning2Text"), 0.f, 6.f, 0.f, 0.f);
	// The edit-box display does not use textXY (cEditBox.cpp:41; cScriptManager.cpp:3832-3857).
	CheckTextMargin(TEXT("SecondPasswordDisplay"), 0.f, 0.f, 0.f, 0.f);
	for (const TCHAR* CentredButton : {TEXT("Button_Site"), TEXT("Button_Register"), TEXT("Button_Login"),
		TEXT("Button_Cancel"), TEXT("Button_ServerConnect"), TEXT("Button_ServerExit"),
		TEXT("SecondPasswordKey0"), TEXT("SecondPasswordKey1"), TEXT("SecondPasswordKey2"),
		TEXT("SecondPasswordKey3"), TEXT("SecondPasswordKey4"), TEXT("SecondPasswordKey5"),
		TEXT("SecondPasswordKey6"), TEXT("SecondPasswordKey7"), TEXT("SecondPasswordKey8"),
		TEXT("SecondPasswordKey9"), TEXT("SecondPasswordKeyDelete"), TEXT("SecondPasswordKeyConfirm")})
	{
		CheckButtonTextSlot(CentredButton, 0.f, 4.f, 0.f);
	}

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

	// LXJ-726: atlas brush check - resource must be T_CharMakeAtlas and the UV region must equal
	// the fixed CN2025 rect (normalised by the 1024x1024 atlas size), tolerance 0.5 px.
	auto CheckAtlasBrush = [&Check](const FSlateBrush& Brush, const TCHAR* What, const FBox2D& Rect)
	{
		UTexture2D* AtlasTexture = LoadObject<UTexture2D>(nullptr,
			TEXT("/Game/UI/CharMake/T_CharMakeAtlas.T_CharMakeAtlas"));
		const FBox2f Region(Brush.GetUVRegion());
		const float MinU = Rect.Min.X / 1024.f;
		const float MinV = Rect.Min.Y / 1024.f;
		const float MaxU = Rect.Max.X / 1024.f;
		const float MaxV = Rect.Max.Y / 1024.f;
		Check(AtlasTexture != nullptr && Brush.GetResourceObject() == AtlasTexture &&
			FMath::IsNearlyEqual(Region.Min.X, MinU, 0.0005f) && FMath::IsNearlyEqual(Region.Min.Y, MinV, 0.0005f) &&
			FMath::IsNearlyEqual(Region.Max.X, MaxU, 0.0005f) && FMath::IsNearlyEqual(Region.Max.Y, MaxV, 0.0005f),
			FString::Printf(TEXT("%s atlas brush != T_CharMakeAtlas (%g,%g)-(%g,%g)"),
				What, Rect.Min.X, Rect.Min.Y, Rect.Max.X, Rect.Max.Y));
	};
	auto CheckButtonState = [&Check, &CheckAtlasBrush](const FButtonStyle& Style, const TCHAR* What,
		const FBox2D& Normal, const FBox2D& Over, const FBox2D& Press,
		const FLinearColor& NormalColor, const FLinearColor& OverColor, const FLinearColor& PressColor)
	{
		const FString Prefix(What);
		CheckAtlasBrush(Style.Normal, *(Prefix + TEXT(" normal")), Normal);
		CheckAtlasBrush(Style.Hovered, *(Prefix + TEXT(" over")), Over);
		CheckAtlasBrush(Style.Pressed, *(Prefix + TEXT(" press")), Press);
		Check(Style.NormalForeground.GetSpecifiedColor().Equals(NormalColor, 0.002f),
			FString::Printf(TEXT("%s normal foreground != %s"), What,
				*NormalColor.ToString()));
		Check(Style.HoveredForeground.GetSpecifiedColor().Equals(OverColor, 0.002f),
			FString::Printf(TEXT("%s over foreground != %s"), What, *OverColor.ToString()));
		Check(Style.PressedForeground.GetSpecifiedColor().Equals(PressColor, 0.002f),
			FString::Printf(TEXT("%s press foreground != %s"), What, *PressColor.ToString()));
	};

	UEditableTextBox* Id = Cast<UEditableTextBox>(Find(TEXT("LoginIdBox")));
	UEditableTextBox* Password = Cast<UEditableTextBox>(Find(TEXT("LoginPasswordBox")));
	// LXJ-561: the id box may legitimately hold text after typing / a restored saved account, so
	// only the structural facts are asserted here (the saved-file <-> id equality is checked in
	// the 保存账号 block below when the checkbox is checked and a saved file exists).
	Check(Id != nullptr && !Id->GetIsPassword(), TEXT("id edit box missing/secret"));
	Check(Password != nullptr && Password->GetIsPassword() && Password->GetText().IsEmpty(),
		TEXT("password edit box missing/not secret/not empty"));
	CheckPlacement(TEXT("LoginIdLabel"), 20.f, 32.f, 30.f, 18.f);
	CheckPlacement(TEXT("LoginPasswordLabel"), 20.f, 60.f, 30.f, 18.f);
	CheckPlacement(TEXT("LoginIdBox"), 58.f, 31.f, 120.f, 21.f);
	CheckPlacement(TEXT("LoginPasswordBox"), 58.f, 59.f, 120.f, 21.f);
	Check(Cast<UImage>(Find(TEXT("LoginIdBoxBack"))) != nullptr &&
		Cast<UImage>(Find(TEXT("LoginPasswordBoxBack"))) != nullptr, TEXT("edit box background images missing"));
	// LXJ-727: edit boxes carry no #FONTIDX -> default FONT0 = 11px.
	Check(Id && FMath::IsNearlyEqual(Id->GetWidgetStyle().TextStyle.Font.Size, LoginWidgetFontPointsFromPx(11), 0.01f),
		TEXT("id edit box font != 11px"));
	Check(Password && FMath::IsNearlyEqual(Password->GetWidgetStyle().TextStyle.Font.Size,
		LoginWidgetFontPointsFromPx(11), 0.01f), TEXT("password edit box font != 11px"));
	// LXJ-737: edit boxes carry the imported script face too (FONT0 face 2002_EYA -> SimSun substitute).
	const UObject* LoginScriptFont = LoginWidgetScriptFontObject();
	Check(LoginScriptFont != nullptr && Id && Id->GetWidgetStyle().TextStyle.Font.FontObject == LoginScriptFont,
		TEXT("id edit box font object != T_LoginScriptFont_Font (LXJ-737 SimSun)"));
	Check(LoginScriptFont != nullptr && Password && Password->GetWidgetStyle().TextStyle.Font.FontObject == LoginScriptFont,
		TEXT("password edit box font object != T_LoginScriptFont_Font (LXJ-737 SimSun)"));
	// LXJ-731: fixed edit box #FGCOLOR 255 255 255 / non-active 255 255 255 (cScriptManager.cpp:3832-3857
	// SetActiveTextColor / SetNonactiveTextColor -> FEditableTextBoxStyle ForegroundColor /
	// FocusedForegroundColor).
	Check(Id && Id->GetWidgetStyle().ForegroundColor.GetSpecifiedColor().Equals(
			LoginWidgetScriptColor(255, 255, 255), 0.002f) &&
		Id->GetWidgetStyle().FocusedForegroundColor.GetSpecifiedColor().Equals(
			LoginWidgetScriptColor(255, 255, 255), 0.002f),
		TEXT("id edit box text colour != 255,255,255 (normal/focused)"));
	Check(Password && Password->GetWidgetStyle().ForegroundColor.GetSpecifiedColor().Equals(
			LoginWidgetScriptColor(255, 255, 255), 0.002f) &&
		Password->GetWidgetStyle().FocusedForegroundColor.GetSpecifiedColor().Equals(
			LoginWidgetScriptColor(255, 255, 255), 0.002f),
		TEXT("password edit box text colour != 255,255,255 (normal/focused)"));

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
	// LXJ-727: CN2025 fixed IDDlg.decoded.txt:47/60 #BTNTEXT 25/224 = 225,225,225 / 255,255,255 /
	// 255,255,255 and the label follows the button foreground.
	if (Login && Cancel)
	{
		const FLinearColor OkNormal = LoginWidgetScriptColor(225, 225, 225);
		const FLinearColor OkOver = LoginWidgetScriptColor(255, 255, 255);
		const FLinearColor OkPress = LoginWidgetScriptColor(255, 255, 255);
		CheckButtonState(Login->GetStyle(), TEXT("Button_Login"), LoginWidgetButtonNormal, LoginWidgetButtonOver,
			LoginWidgetButtonPress, OkNormal, OkOver, OkPress);
		CheckButtonState(Cancel->GetStyle(), TEXT("Button_Cancel"), LoginWidgetButtonNormal, LoginWidgetButtonOver,
			LoginWidgetButtonPress, OkNormal, OkOver, OkPress);
		const UTextBlock* LoginLabel = Cast<UTextBlock>(Login->GetContent());
		const UTextBlock* CancelLabel = Cast<UTextBlock>(Cancel->GetContent());
		Check(LoginLabel && LoginLabel->GetColorAndOpacity() == FSlateColor::UseForeground(),
			TEXT("login button label does not follow button foreground"));
		Check(CancelLabel && CancelLabel->GetColorAndOpacity() == FSlateColor::UseForeground(),
			TEXT("cancel button label does not follow button foreground"));
	}
	CheckPlacement(TEXT("Button_Login"), 37.f, 114.f, 56.f, 19.f);
	CheckPlacement(TEXT("Button_Cancel"), 107.f, 114.f, 56.f, 19.f);

	// ---- LXJ-555/724: 2026 install reference extras (top buttons + 保存账号) + owner-shot login bars / 16+ badge ----
	UButton* SiteButton = Cast<UButton>(Find(TEXT("Button_Site")));
	UButton* RegisterButton = Cast<UButton>(Find(TEXT("Button_Register")));
	Check(SiteButton && SiteButton->GetIsEnabled() && TextOf(TEXT("SiteButtonText")) == TEXT("游戏官网") &&
		SiteButton->OnClicked.IsBound(), TEXT("site button missing/disabled/text/binding"));
	Check(RegisterButton && RegisterButton->GetIsEnabled() &&
		TextOf(TEXT("RegisterButtonText")) == TEXT("账号注册") && RegisterButton->OnClicked.IsBound(),
		TEXT("register button missing/disabled/text/binding"));
	CheckPlacement(TEXT("Button_Site"), 25.f, -30.f, 70.f, 21.f);
	CheckPlacement(TEXT("Button_Register"), 102.f, -30.f, 70.f, 21.f);
	// LXJ-727: fixed #BTNTEXT 1198/1199 = 225,225,225 / 255,255,255 / 255,255,50; over rect == normal rect.
	if (SiteButton && RegisterButton)
	{
		const FLinearColor TopNormal = LoginWidgetScriptColor(225, 225, 225);
		const FLinearColor TopOver = LoginWidgetScriptColor(255, 255, 255);
		const FLinearColor TopPress = LoginWidgetScriptColor(255, 255, 50);
		CheckButtonState(SiteButton->GetStyle(), TEXT("Button_Site"), LoginWidgetTopButtonNormal,
			LoginWidgetTopButtonNormal, LoginWidgetTopButtonPress, TopNormal, TopOver, TopPress);
		CheckButtonState(RegisterButton->GetStyle(), TEXT("Button_Register"), LoginWidgetTopButtonNormal,
			LoginWidgetTopButtonNormal, LoginWidgetTopButtonPress, TopNormal, TopOver, TopPress);
		const UTextBlock* SiteLabel = Cast<UTextBlock>(SiteButton->GetContent());
		const UTextBlock* RegisterLabel = Cast<UTextBlock>(RegisterButton->GetContent());
		Check(SiteLabel && SiteLabel->GetColorAndOpacity() == FSlateColor::UseForeground(),
			TEXT("site button label does not follow button foreground"));
		Check(RegisterLabel && RegisterLabel->GetColorAndOpacity() == FSlateColor::UseForeground(),
			TEXT("register button label does not follow button foreground"));
	}

	UCheckBox* SaveCheck = Cast<UCheckBox>(Find(TEXT("LoginSaveAccount")));
	Check(SaveCheck != nullptr, TEXT("save-account check box missing"));
	// LXJ-561: checked is legal when a remembered account was restored from Saved/LXJLoginAccount.txt.
	if (SaveCheck && SaveCheck->IsChecked())
	{
		FString SavedAccount;
		bool bRemember = false;
		LXJOfflineSave::LoadSettings(SavedAccount, bRemember);
		const bool bHasSavedAccount = bRemember && !SavedAccount.IsEmpty();
		UEditableTextBox* SavedIdBox = Cast<UEditableTextBox>(Find(TEXT("LoginIdBox")));
		Check(!bHasSavedAccount || (SavedIdBox && SavedIdBox->GetText().ToString() == SavedAccount),
			TEXT("save-account checked: saved settings account does not match LoginIdBox"));
	}
	Check(TextOf(TEXT("LoginSaveAccountText")) == TEXT("保存账号"), TEXT("save-account label text != 保存账号"));
	CheckPlacement(TEXT("LoginSaveAccount"), 24.f, 86.f, 16.f, 16.f);
	CheckPlacement(TEXT("LoginSaveAccountText"), 43.f, 84.f, 90.f, 18.f);
	// LXJ-739: the 保存账号 row sits below the installed client's password edit box (bottom 80)
	// and must not intersect the password row or the bottom buttons (top 114).
	auto SlotRectOf = [&Find](const TCHAR* WidgetName, FBox2D& OutRect) -> bool
	{
		UWidget* Child = Find(WidgetName);
		UCanvasPanelSlot* ChildSlot = Child ? Cast<UCanvasPanelSlot>(Child->Slot) : nullptr;
		if (!ChildSlot)
		{
			return false;
		}
		const FVector2D Pos = ChildSlot->GetPosition();
		OutRect = FBox2D(Pos, Pos + ChildSlot->GetSize());
		return true;
	};
	for (const TCHAR* SaveWidget : {TEXT("LoginSaveAccount"), TEXT("LoginSaveAccountText")})
	{
		FBox2D SaveRect;
		const bool bHasSaveRect = SlotRectOf(SaveWidget, SaveRect);
		Check(bHasSaveRect, FString::Printf(TEXT("%s geometry missing for overlap check"), SaveWidget));
		for (const TCHAR* Neighbour : {TEXT("LoginIdLabel"), TEXT("LoginIdBox"), TEXT("LoginPasswordLabel"),
			TEXT("LoginPasswordBox"), TEXT("LoginPasswordBoxBack"), TEXT("Button_Login"), TEXT("Button_Cancel")})
		{
			FBox2D NeighbourRect;
			if (!bHasSaveRect || !SlotRectOf(Neighbour, NeighbourRect))
			{
				continue;
			}
			const bool bOverlaps = SaveRect.Min.X < NeighbourRect.Max.X && NeighbourRect.Min.X < SaveRect.Max.X &&
				SaveRect.Min.Y < NeighbourRect.Max.Y && NeighbourRect.Min.Y < SaveRect.Max.Y;
			Check(!bOverlaps, FString::Printf(TEXT("%s overlaps %s"), SaveWidget, Neighbour));
		}
	}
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
	UImage* BarBottomTile = Cast<UImage>(Find(TEXT("LoginBarBottomTile")));
	UImage* BarBottom = Cast<UImage>(Find(TEXT("LoginBarBottom")));
	UTexture2D* TopBarTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarTop.T_LoginBarTop"));
	UTexture2D* BottomBarTileTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarBottom.T_LoginBarBottom"));
	UTexture2D* BottomBarTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarBottomLogo.T_LoginBarBottomLogo"));
	Check(BarTop && TopBarTexture && BarTop->GetBrush().GetResourceObject() == TopBarTexture,
		TEXT("LoginBarTop missing / not T_LoginBarTop"));
	Check(BarBottomTile && BottomBarTileTexture &&
		BarBottomTile->GetBrush().GetResourceObject() == BottomBarTileTexture,
		TEXT("LoginBarBottomTile missing / not T_LoginBarBottom"));
	Check(BarBottom && BottomBarTexture && BarBottom->GetBrush().GetResourceObject() == BottomBarTexture,
		TEXT("LoginBarBottom missing / not T_LoginBarBottomLogo"));
	// LXJ-777/784: top bar and the plain bottom-bar tile are 1:1 centred wrapped bars (anchor
	// 0.5..1, Left=-1536 / Right=-2560, Horizontal tiling); the publisher-logo bottom bar is a
	// non-tiled 1024x128 image centred horizontally on the bottom edge (no wrap: the old tiled logo
	// wrapped the eyasoft tail onto screen x 0..10).
	CheckSlotAnchors(TEXT("LoginBarTop"), 0.5f, 0.f, 1.f, 0.f);
	CheckSlotAnchors(TEXT("LoginBarBottomTile"), 0.5f, 1.f, 1.f, 1.f);
	CheckSlotAnchors(TEXT("LoginBarBottom"), 0.5f, 1.f, 0.5f, 1.f);
	for (UImage* BarImage : {BarTop, BarBottomTile})
	{
		if (BarImage == nullptr)
		{
			continue;
		}
		const FSlateBrush& BarBrush = BarImage->GetBrush();
		const FString BarName = BarImage->GetFName().ToString();
		Check(BarBrush.Tiling == ESlateBrushTileType::Horizontal &&
			BarBrush.ImageSize.Equals(FVector2D(1024.f, 128.f)),
			FString::Printf(TEXT("%s brush not 1024x128 horizontal tiling"), *BarName));
		if (UCanvasPanelSlot* BarSlot = Cast<UCanvasPanelSlot>(BarImage->Slot))
		{
			const bool bTop = BarName == TEXT("LoginBarTop");
			const FMargin Expected = bTop ? FMargin(-1536.f, 0.f, -2560.f, 128.f)
				: FMargin(-1536.f, -128.f, -2560.f, 128.f);
			const FMargin Actual = BarSlot->GetOffsets();
			const bool bSameOffsets = FMath::IsNearlyEqual(Actual.Left, Expected.Left, 0.01f) &&
				FMath::IsNearlyEqual(Actual.Top, Expected.Top, 0.01f) &&
				FMath::IsNearlyEqual(Actual.Right, Expected.Right, 0.01f) &&
				FMath::IsNearlyEqual(Actual.Bottom, Expected.Bottom, 0.01f);
			Check(bSameOffsets,
				FString::Printf(TEXT("%s offsets (%g,%g,%g,%g) != (%g,%g,%g,%g)"), *BarName,
					Actual.Left, Actual.Top, Actual.Right, Actual.Bottom,
					Expected.Left, Expected.Top, Expected.Right, Expected.Bottom));
		}
	}
	if (BarBottom)
	{
		Check(BarBottom->GetBrush().Tiling == ESlateBrushTileType::NoTile &&
			BarBottom->GetBrush().ImageSize.Equals(FVector2D(1024.f, 128.f)),
			TEXT("LoginBarBottom logo brush not 1024x128 NoTile"));
		if (UCanvasPanelSlot* LogoSlot = Cast<UCanvasPanelSlot>(BarBottom->Slot))
		{
			const FVector2D LogoPos = LogoSlot->GetPosition();
			const FVector2D LogoSize = LogoSlot->GetSize();
			Check(LogoSlot->GetAlignment().Equals(FVector2D(0.5f, 1.f), 0.001f) &&
				FMath::IsNearlyEqual(LogoPos.X, 0.f, 0.01f) && FMath::IsNearlyEqual(LogoPos.Y, 0.f, 0.01f) &&
				LogoSize.Equals(FVector2D(1024.f, 128.f), 0.01f),
				FString::Printf(TEXT("LoginBarBottom logo placement (%g,%g) size (%g,%g) != (0,0) 1024x128 centred"),
					LogoPos.X, LogoPos.Y, LogoSize.X, LogoSize.Y));
		}
	}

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

	// ---- LXJ-556 + LXJ-725: server list layer (fixed CN2025 ServerListDlg.bin) -----------------
	USizeBox* ServerListSize = Cast<USizeBox>(Find(TEXT("ServerListSize")));
	Check(ServerListSize != nullptr, TEXT("ServerListSize missing"));
	if (ServerListSize)
	{
		Check(FMath::IsNearlyEqual(ServerListSize->GetWidthOverride(), 251.f, 0.01f) &&
			FMath::IsNearlyEqual(ServerListSize->GetHeightOverride(), 389.f, 0.01f),
			FString::Printf(TEXT("server list size %.0fx%.0f != 251x389"),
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
			Check(LayerSlot->GetPosition().Equals(FVector2D(0.f, -50.f), 0.01f),
				FString::Printf(TEXT("server list position %s != (0,-50)"), *LayerSlot->GetPosition().ToString()));
			Check(LayerSlot->GetSize().Equals(FVector2D(251.f, 389.f), 0.01f),
				FString::Printf(TEXT("server list slot size %s != (251,389)"), *LayerSlot->GetSize().ToString()));
		}
		else
		{
			Check(false, TEXT("server list slot is not a canvas slot"));
		}
	}
	Check(TextOf(TEXT("ServerListTitleText")) == TEXT("服务器列表"), TEXT("server list title text != 服务器列表"));
	Check(TextOf(TEXT("ServerListHeaderText")) == TEXT("服务器名称"), TEXT("server list header text != 服务器名称"));
	CheckPlacement(TEXT("ServerListTitleText"), 15.f, 3.f, 180.f, 26.f);
	// LXJ-731: fixed ServerListDlg.bin title $STATIC #FONTIDX 2 (14 px), #SHADOW 1, #FGCOLOR 255 255 255,
	// no #TEXTALIGN (default left); 连接/退出 pushup buttons #FONTIDX default 0 (11 px), #TEXTALIGN 2
	// (centre), no #SHADOW (#BTNTEXT colours asserted through the button styles below).
	// LXJ-734: LISTCTRL header/rows are asserted below from the fixed cListCtrl.cpp/cReportItem.h code.
	CheckFontPoints(TEXT("ServerListTitleText"), LoginWidgetFontPointsFromPx(14));
	CheckTextJustify(TEXT("ServerListTitleText"), ETextJustify::Left);
	CheckShadow(TEXT("ServerListTitleText"), true);
	CheckTextColor(TEXT("ServerListTitleText"), 255, 255, 255);
	// LXJ-734: LISTCTRL text.  Fixed cListCtrl.cpp:103-116 (header) / :126-133 (rows) draws both
	// header and rows with m_wFontIdx (no #FONTIDX in the script -> FONT0, lfHeight -11 =
	// cWindowManager.cpp:205 -> 8.25 pt), left aligned from m_textRelRect (3,4), header top
	// abs.y+4, row top abs.y+headHeight+4+bodyHeight*i, no shadow.  Colours: cReportItem.h:28 RITEM
	// default 0xffffffff (white) and :84 InsertColoumn default RGB_HALF(255,255,255) (white); the
	// selected row yellow is the original screenshot measurement sRGB(255,219,0) (see
	// LoginWidgetServerRowColor).
	CheckPlacement(TEXT("ServerListHeaderText"), 98.f, 34.f, 120.f, 23.f);
	CheckFontPoints(TEXT("ServerListHeaderText"), LoginWidgetFontPointsFromPx(11));
	CheckTextJustify(TEXT("ServerListHeaderText"), ETextJustify::Left);
	CheckShadow(TEXT("ServerListHeaderText"), false);
	CheckTextColor(TEXT("ServerListHeaderText"), 255, 255, 255);
	CheckTextMargin(TEXT("ServerListHeaderText"), 0.f, 0.f, 0.f, 0.f);
	CheckFontPoints(TEXT("ServerConnectText"), LoginWidgetFontPointsFromPx(11));
	CheckFontPoints(TEXT("ServerExitText"), LoginWidgetFontPointsFromPx(11));
	CheckTextJustify(TEXT("ServerConnectText"), ETextJustify::Center);
	CheckTextJustify(TEXT("ServerExitText"), ETextJustify::Center);
	CheckShadow(TEXT("ServerConnectText"), false);
	CheckShadow(TEXT("ServerExitText"), false);
	UImage* ServerPlate = Cast<UImage>(Find(TEXT("ServerListPlate")));
	Check(ServerPlate != nullptr, TEXT("ServerListPlate missing"));
	if (ServerPlate)
	{
		CheckAtlasBrush(ServerPlate->GetBrush(), TEXT("ServerListPlate"), LoginWidgetServerListPlateRect);
	}
	Check(Find(TEXT("ServerListTitleBar")) == nullptr && Find(TEXT("ServerListBody")) == nullptr,
		TEXT("server list still has the LXJ-725 approximated title/body images"));
	UImage* ServerHead = Cast<UImage>(Find(TEXT("ServerListHead")));
	Check(ServerHead != nullptr, TEXT("ServerListHead missing"));
	if (ServerHead)
	{
		CheckAtlasBrush(ServerHead->GetBrush(), TEXT("ServerListHead"), LoginWidgetServerListHeadRect);
	}
	CheckPlacement(TEXT("ServerListHead"), 30.f, 30.f, 200.f, 20.f);
	const TCHAR* ExpectedServerNames[4] = {TEXT("剑啸苍穹(新服)"), TEXT("群雄逐鹿"), TEXT("金戈铁马"), TEXT("卧虎藏龙")};
	const TCHAR* ExpectedServerNumbers[4] = {TEXT("1"), TEXT("2"), TEXT("3"), TEXT("4")};
	for (int32 Row = 0; Row < 4; ++Row)
	{
		const FString RowPrefix = FString::Printf(TEXT("ServerRow%d"), Row);
		Check(TextOf(*(RowPrefix + TEXT("Name"))) == ExpectedServerNames[Row],
			FString::Printf(TEXT("server row %d name != %s"), Row, ExpectedServerNames[Row]));
		Check(TextOf(*(RowPrefix + TEXT("Number"))) == ExpectedServerNumbers[Row],
			FString::Printf(TEXT("server row %d number != %s"), Row, ExpectedServerNumbers[Row]));
		CheckPlacement(*(RowPrefix + TEXT("Number")), 33.f, 57.f + 25.f * Row, 65.f, 25.f);
		CheckPlacement(*(RowPrefix + TEXT("Name")), 98.f, 57.f + 25.f * Row, 120.f, 25.f);
		CheckFontPoints(*(RowPrefix + TEXT("Number")), LoginWidgetFontPointsFromPx(11));
		CheckFontPoints(*(RowPrefix + TEXT("Name")), LoginWidgetFontPointsFromPx(11));
		CheckTextJustify(*(RowPrefix + TEXT("Number")), ETextJustify::Left);
		CheckTextJustify(*(RowPrefix + TEXT("Name")), ETextJustify::Left);
		CheckShadow(*(RowPrefix + TEXT("Number")), false);
		CheckShadow(*(RowPrefix + TEXT("Name")), false);
		CheckTextMargin(*(RowPrefix + TEXT("Number")), 0.f, 0.f, 0.f, 0.f);
		CheckTextMargin(*(RowPrefix + TEXT("Name")), 0.f, 0.f, 0.f, 0.f);
		UButton* RowButton = Cast<UButton>(Find(*(RowPrefix + TEXT("Button"))));
		Check(RowButton != nullptr && RowButton->OnClicked.IsBound(),
			FString::Printf(TEXT("server row %d button missing/no click binding"), Row));
		CheckPlacement(*(RowPrefix + TEXT("Button")), 30.f, 53.f + 25.f * Row, 200.f, 25.f);
		if (RowButton)
		{
			CheckAtlasBrush(RowButton->GetStyle().Hovered, *(RowPrefix + TEXT(" hover")), LoginWidgetServerListOverRect);
			CheckAtlasBrush(RowButton->GetStyle().Pressed, *(RowPrefix + TEXT(" press")), LoginWidgetServerListOverRect);
		}
	}
	// State-aware: after a real Slate click any row 0..3 may be the selected (yellow) one.
	Check(SelectedServerIndex >= 0 && SelectedServerIndex <= 3, TEXT("selected server index out of range"));
	auto CheckServerRowColor = [&Find, &Check](const TCHAR* WidgetName, bool bSelected)
	{
		const UTextBlock* Block = Cast<UTextBlock>(Find(WidgetName));
		Check(Block != nullptr, FString::Printf(TEXT("%s missing (row colour)"), WidgetName));
		if (!Block)
		{
			return;
		}
		const FLinearColor Actual = Block->GetColorAndOpacity().GetSpecifiedColor();
		const FLinearColor Expected = LoginWidgetServerRowColor(bSelected);
		Check(Actual.Equals(Expected, 0.002f),
			FString::Printf(TEXT("%s colour (%.4f,%.4f,%.4f,%.4f) != expected (%.4f,%.4f,%.4f,%.4f) selected=%d"),
				WidgetName, Actual.R, Actual.G, Actual.B, Actual.A, Expected.R, Expected.G, Expected.B,
				Expected.A, bSelected ? 1 : 0));
		if (bSelected)
		{
			// The selected row must encode to the measured original-client sRGB bytes (255,219,0).
			const FColor Encoded = Actual.ToFColor(true);
			Check(Encoded.R == 255 && Encoded.G == 219 && Encoded.B == 0 && Encoded.A == 255,
				FString::Printf(TEXT("%s selected row sRGB (%d,%d,%d,%d) != (255,219,0,255)"),
					WidgetName, Encoded.R, Encoded.G, Encoded.B, Encoded.A));
		}
	};
	for (int32 Row = 0; Row < 4; ++Row)
	{
		const bool bSelected = (Row == SelectedServerIndex);
		const FString RowPrefix = FString::Printf(TEXT("ServerRow%d"), Row);
		CheckServerRowColor(*(RowPrefix + TEXT("Number")), bSelected);
		CheckServerRowColor(*(RowPrefix + TEXT("Name")), bSelected);
	}

	UButton* ServerConnect = Cast<UButton>(Find(TEXT("Button_ServerConnect")));
	UButton* ServerExit = Cast<UButton>(Find(TEXT("Button_ServerExit")));
	Check(ServerConnect && ServerConnect->GetIsEnabled() && ServerConnect->OnClicked.IsBound() &&
		TextOf(TEXT("ServerConnectText")) == TEXT("连接"), TEXT("server connect button missing/disabled/text"));
	Check(ServerExit && ServerExit->GetIsEnabled() && ServerExit->OnClicked.IsBound() &&
		TextOf(TEXT("ServerExitText")) == TEXT("退出"), TEXT("server exit button missing/disabled/text"));
	CheckPlacement(TEXT("Button_ServerConnect"), 40.f, 350.f, 75.f, 19.f);
	CheckPlacement(TEXT("Button_ServerExit"), 140.f, 350.f, 75.f, 19.f);
	const FLinearColor ServerOk = LoginWidgetScriptColor(255, 255, 220);
	const FLinearColor ServerInk = LoginWidgetScriptColor(225, 225, 225);
	const FLinearColor ServerOver = LoginWidgetScriptColor(255, 255, 150);
	const FLinearColor ServerPress = LoginWidgetScriptColor(255, 255, 0);
	if (ServerConnect)
	{
		CheckButtonState(ServerConnect->GetStyle(), TEXT("Button_ServerConnect"),
			LoginWidgetServerButtonNormal, LoginWidgetServerButtonOver, LoginWidgetServerButtonPress,
			ServerOk, ServerOver, ServerPress);
		const UTextBlock* Label = Cast<UTextBlock>(ServerConnect->GetContent());
		Check(Label != nullptr && !Label->GetColorAndOpacity().IsColorSpecified(),
			TEXT("server connect label is not using the button foreground colour"));
	}
	if (ServerExit)
	{
		CheckButtonState(ServerExit->GetStyle(), TEXT("Button_ServerExit"),
			LoginWidgetServerButtonNormal, LoginWidgetServerButtonOver, LoginWidgetServerButtonPress,
			ServerInk, ServerOver, ServerPress);
		const UTextBlock* Label = Cast<UTextBlock>(ServerExit->GetContent());
		Check(Label != nullptr && !Label->GetColorAndOpacity().IsColorSpecified(),
			TEXT("server exit label is not using the button foreground colour"));
	}

	// ---- LXJ-557 + LXJ-725: second-password layer (fixed CN2025 NumberPad.bin) -------------------
	USizeBox* SecondSize = Cast<USizeBox>(Find(TEXT("SecondPasswordSize")));
	Check(SecondSize != nullptr, TEXT("SecondPasswordSize missing"));
	if (SecondSize)
	{
		Check(FMath::IsNearlyEqual(SecondSize->GetWidthOverride(), 196.f, 0.01f) &&
			FMath::IsNearlyEqual(SecondSize->GetHeightOverride(), 200.f, 0.01f),
			FString::Printf(TEXT("second password size %.0fx%.0f != 196x200"),
				SecondSize->GetWidthOverride(), SecondSize->GetHeightOverride()));
		if (UCanvasPanelSlot* SecondSlot = Cast<UCanvasPanelSlot>(SecondSize->Slot))
		{
			const FAnchors SecondAnchors = SecondSlot->GetAnchors();
			Check(FMath::IsNearlyEqual(SecondAnchors.Minimum.X, 0.5f, 0.001f) &&
				FMath::IsNearlyEqual(SecondAnchors.Minimum.Y, 0.5f, 0.001f) &&
				FMath::IsNearlyEqual(SecondAnchors.Maximum.X, 0.5f, 0.001f) &&
				FMath::IsNearlyEqual(SecondAnchors.Maximum.Y, 0.5f, 0.001f),
				TEXT("second password not anchored centre"));
			Check(SecondSlot->GetAlignment().Equals(FVector2D(0.5f, 0.5f), 0.01f),
				TEXT("second password alignment != (0.5,0.5)"));
			Check(SecondSlot->GetPosition().Equals(FVector2D(0.f, -30.f), 0.01f),
				FString::Printf(TEXT("second password position %s != (0,-30)"), *SecondSlot->GetPosition().ToString()));
			Check(SecondSlot->GetSize().Equals(FVector2D(196.f, 200.f), 0.01f),
				FString::Printf(TEXT("second password slot size %s != (196,200)"), *SecondSlot->GetSize().ToString()));
		}
		else
		{
			Check(false, TEXT("second password slot is not a canvas slot"));
		}
	}
	UImage* SecondPlate = Cast<UImage>(Find(TEXT("SecondPasswordPlate")));
	UImage* SecondBody = Cast<UImage>(Find(TEXT("SecondPasswordBody")));
	Check(SecondPlate != nullptr && SecondBody != nullptr, TEXT("second password plate/body images missing"));
	if (SecondPlate)
	{
		CheckAtlasBrush(SecondPlate->GetBrush(), TEXT("SecondPasswordPlate"), LoginWidgetNumberPadPlateRect);
	}
	if (SecondBody)
	{
		CheckAtlasBrush(SecondBody->GetBrush(), TEXT("SecondPasswordBody"), LoginWidgetNumberPadBodyRect);
	}
	Check(Find(TEXT("SecondPasswordTitleBar")) == nullptr, TEXT("second password title bar image should be replaced by the 196x110 plate"));
	CheckPlacement(TEXT("SecondPasswordPlate"), 0.f, 0.f, 196.f, 110.f);
	CheckPlacement(TEXT("SecondPasswordBody"), 0.f, 110.f, 196.f, 100.f);
	Check(TextOf(TEXT("SecondPasswordTitleText")) == TEXT("二级密码"), TEXT("second password title text != 二级密码"));
	Check(TextOf(TEXT("SecondPasswordPromptText")) == TEXT("请输入二级密码。"), TEXT("second password prompt text != 请输入二级密码。"));
	Check(TextOf(TEXT("SecondPasswordWarning1Text")) == TEXT("二级密码仅用于游戏内，"), TEXT("second password warning 1 text mismatch"));
	Check(TextOf(TEXT("SecondPasswordWarning2Text")) == TEXT("官方不会以任何形式要求玩家在“任何网页”中输入二级密码！"),
		TEXT("second password warning 2 text mismatch"));
	// LXJ-730: fixed NumberPad.bin text attributes: title/NUMBERPAD_STC_NOTICE/noticeLine1,2 have
	// #FONTIDX 2 (14 px) and #SHADOW 1; confirm key and editbox display have neither #FONTIDX (11 px)
	// nor #SHADOW; digits 0-9 and delete keep the default 11 px and carry #SHADOW 1.
	CheckFontPoints(TEXT("SecondPasswordTitleText"), LoginWidgetFontPointsFromPx(14));
	CheckFontPoints(TEXT("SecondPasswordPromptText"), LoginWidgetFontPointsFromPx(14));
	CheckFontPoints(TEXT("SecondPasswordWarning1Text"), LoginWidgetFontPointsFromPx(14));
	CheckFontPoints(TEXT("SecondPasswordWarning2Text"), LoginWidgetFontPointsFromPx(14));
	CheckFontPoints(TEXT("SecondPasswordConfirmText"), LoginWidgetFontPointsFromPx(11));
	CheckFontPoints(TEXT("SecondPasswordDisplay"), LoginWidgetFontPointsFromPx(11));
	CheckFontPoints(TEXT("SecondPasswordDeleteText"), LoginWidgetFontPointsFromPx(11));
	CheckShadow(TEXT("SecondPasswordTitleText"), true);
	CheckShadow(TEXT("SecondPasswordPromptText"), true);
	CheckShadow(TEXT("SecondPasswordWarning1Text"), true);
	CheckShadow(TEXT("SecondPasswordWarning2Text"), true);
	CheckShadow(TEXT("SecondPasswordDeleteText"), true);
	CheckShadow(TEXT("SecondPasswordConfirmText"), false);
	CheckShadow(TEXT("SecondPasswordDisplay"), false);
	for (int32 Digit = 0; Digit <= 9; ++Digit)
	{
		const FString DigitName = FString::Printf(TEXT("SecondPasswordDigit%dText"), Digit);
		CheckFontPoints(*DigitName, LoginWidgetFontPointsFromPx(11));
		CheckShadow(*DigitName, true);
	}
	CheckPlacement(TEXT("SecondPasswordBoxBack"), 38.f, 35.f, 120.f, 21.f);
	CheckPlacement(TEXT("SecondPasswordTitleText"), 15.f, 3.f, 120.f, 22.f);
	CheckPlacement(TEXT("SecondPasswordDisplay"), 38.f, 35.f, 120.f, 21.f);
	CheckPlacement(TEXT("SecondPasswordPromptText"), -390.f, 215.f, 998.f, 20.f);
	CheckPlacement(TEXT("SecondPasswordWarning1Text"), -390.f, 250.f, 998.f, 20.f);
	CheckPlacement(TEXT("SecondPasswordWarning2Text"), -390.f, 270.f, 998.f, 20.f);
	// LXJ-739: installed original client runtime key order (owner screenshot 04):
	// 4 2 3 / 5 8 1 / 9 7 6 (the static script lists 7 8 9 / 4 5 6 / 1 2 3).
	const int32 SecondPasswordKeyRows[3][3] = {{4, 2, 3}, {5, 8, 1}, {9, 7, 6}};
	const FLinearColor PadLight = LoginWidgetScriptColor(255, 255, 255);
	const FLinearColor PadOver = LoginWidgetScriptColor(255, 255, 0);
	const FLinearColor PadPress = LoginWidgetScriptColor(255, 255, 0);
	const FLinearColor PadConfirm = LoginWidgetScriptColor(225, 225, 100);
	for (int32 Row = 0; Row < 3; ++Row)
	{
		for (int32 Col = 0; Col < 3; ++Col)
		{
			const int32 Digit = SecondPasswordKeyRows[Row][Col];
			UButton* KeyButton = Cast<UButton>(Find(*FString::Printf(TEXT("SecondPasswordKey%d"), Digit)));
			Check(KeyButton != nullptr && KeyButton->GetIsEnabled() && KeyButton->GetVisibility() == ESlateVisibility::Visible,
				FString::Printf(TEXT("second password key %d button missing/disabled/not Visible"), Digit));
			Check(KeyButton && KeyButton->OnClicked.IsBound(),
				FString::Printf(TEXT("second password key %d OnClicked not bound"), Digit));
			Check(TextOf(*FString::Printf(TEXT("SecondPasswordDigit%dText"), Digit)) == FString::FromInt(Digit),
				FString::Printf(TEXT("second password digit %d text mismatch"), Digit));
			CheckPlacement(*FString::Printf(TEXT("SecondPasswordKey%d"), Digit),
				31.f + 50.f * Col, 65.f + 25.f * Row, 37.f, 20.f);
			if (KeyButton)
			{
				const FString KeyName = FString::Printf(TEXT("SecondPasswordKey%d"), Digit);
				CheckButtonState(KeyButton->GetStyle(), *KeyName, LoginWidgetNumberPadKeyNormal,
					LoginWidgetNumberPadKeyOver, LoginWidgetNumberPadKeyPress, PadLight, PadOver, PadPress);
				const UTextBlock* Label = Cast<UTextBlock>(KeyButton->GetContent());
				Check(Label != nullptr && !Label->GetColorAndOpacity().IsColorSpecified(),
					FString::Printf(TEXT("%s label is not using the button foreground colour"), *KeyName));
			}
		}
	}
	CheckPlacement(TEXT("SecondPasswordKey0"), 31.f, 140.f, 86.f, 20.f);
	CheckPlacement(TEXT("SecondPasswordKeyDelete"), 131.f, 140.f, 37.f, 20.f);
	CheckPlacement(TEXT("SecondPasswordKeyConfirm"), 101.f, 173.f, 67.f, 19.f);
	CheckPlacement(TEXT("SecondPasswordKeyClose"), 175.f, 0.f, 21.f, 19.f);
	Check(TextOf(TEXT("SecondPasswordDigit0Text")) == TEXT("0"), TEXT("second password zero text != 0"));
	Check(TextOf(TEXT("SecondPasswordDeleteText")) == TEXT("删除"), TEXT("second password delete text != 删除"));
	Check(TextOf(TEXT("SecondPasswordConfirmText")) == TEXT("确认"), TEXT("second password confirm text != 确认"));
	Check(Find(TEXT("SecondPasswordCloseText")) == nullptr, TEXT("second password close key must not have a caption (fixed script has no text/BTNTEXT)"));
	if (UButton* ZeroButton = Cast<UButton>(Find(TEXT("SecondPasswordKey0"))))
	{
		CheckButtonState(ZeroButton->GetStyle(), TEXT("SecondPasswordKey0"), LoginWidgetServerButtonNormal,
			LoginWidgetServerButtonOver, LoginWidgetServerButtonPress, PadLight, PadOver, PadPress);
		const UTextBlock* Label = Cast<UTextBlock>(ZeroButton->GetContent());
		Check(Label != nullptr && !Label->GetColorAndOpacity().IsColorSpecified(),
			TEXT("SecondPasswordKey0 label is not using the button foreground colour"));
	}
	if (UButton* DeleteButton = Cast<UButton>(Find(TEXT("SecondPasswordKeyDelete"))))
	{
		CheckButtonState(DeleteButton->GetStyle(), TEXT("SecondPasswordKeyDelete"), LoginWidgetNumberPadKeyNormal,
			LoginWidgetNumberPadKeyOver, LoginWidgetNumberPadKeyPress, PadLight, PadOver, PadPress);
		const UTextBlock* Label = Cast<UTextBlock>(DeleteButton->GetContent());
		Check(Label != nullptr && !Label->GetColorAndOpacity().IsColorSpecified(),
			TEXT("SecondPasswordKeyDelete label is not using the button foreground colour"));
	}
	if (UButton* ConfirmButton = Cast<UButton>(Find(TEXT("SecondPasswordKeyConfirm"))))
	{
		CheckButtonState(ConfirmButton->GetStyle(), TEXT("SecondPasswordKeyConfirm"), LoginWidgetServerButtonNormal,
			LoginWidgetServerButtonOver, LoginWidgetServerButtonPress, PadConfirm, PadOver, PadPress);
		const UTextBlock* Label = Cast<UTextBlock>(ConfirmButton->GetContent());
		Check(Label != nullptr && !Label->GetColorAndOpacity().IsColorSpecified(),
			TEXT("SecondPasswordKeyConfirm label is not using the button foreground colour"));
	}
	if (UButton* CloseButton = Cast<UButton>(Find(TEXT("SecondPasswordKeyClose"))))
	{
		CheckButtonState(CloseButton->GetStyle(), TEXT("SecondPasswordKeyClose"), LoginWidgetNumberPadCloseNormal,
			LoginWidgetNumberPadCloseOver, LoginWidgetNumberPadClosePress, PadLight, PadLight, PadLight);
		Check(CloseButton->GetContent() == nullptr, TEXT("second password close key content must be empty"));
	}
	for (const TCHAR* HitName : {TEXT("SecondPasswordKey0"), TEXT("SecondPasswordKeyDelete"), TEXT("SecondPasswordKeyConfirm"), TEXT("SecondPasswordKeyClose")})
	{
		UButton* HitButton = Cast<UButton>(Find(HitName));
		Check(HitButton != nullptr && HitButton->GetIsEnabled() && HitButton->GetVisibility() == ESlateVisibility::Visible &&
			HitButton->OnClicked.IsBound(),
			FString::Printf(TEXT("%s button missing/disabled/not Visible/OnClicked not bound"), HitName));
	}
	UTextBlock* SecondDisplay = Cast<UTextBlock>(Find(TEXT("SecondPasswordDisplay")));
	Check(SecondDisplay != nullptr && SecondDisplay->GetText().ToString().Len() == SecondPasswordCode().Len(),
		TEXT("second password masked display length != code length"));
	// LXJ-735: fixed source cNumberPadDialog.cpp IncreaseUnit caps the code at MAX_CIPHER 4
	// (an extra key press past 4 digits is dropped) and DecreaseUnit removes the last digit.
	{
		FString& Code = SecondPasswordCode();
		Code.Reset();
		for (int32 Press = 0; Press < 5; ++Press)
		{
			SecondPasswordAppendDigit(this, Press + 1);
		}
		Check(Code == TEXT("1234"),
			FString::Printf(TEXT("second password cap: 5 presses 1..5 must keep 1234 (max 4), got %s"), *Code));
		Check(SecondDisplay != nullptr && SecondDisplay->GetText().ToString() == TEXT("****"),
			TEXT("second password cap: masked display must show 4 stars after 5 presses"));
		OnSecondPasswordDeleteClicked();
		Check(Code == TEXT("123"),
			FString::Printf(TEXT("second password delete: expected 123 after one delete, got %s"), *Code));
		Check(SecondDisplay != nullptr && SecondDisplay->GetText().ToString() == TEXT("***"),
			TEXT("second password delete: masked display must show 3 stars after one delete"));
		Code.Reset();
		SecondPasswordRefreshDisplay(this);
	}

	const bool bServerListVisible = ServerListSize &&
		ServerListSize->GetVisibility() != ESlateVisibility::Collapsed;
	const bool bDialogVisible = Box &&
		Box->GetVisibility() != ESlateVisibility::Collapsed;
	const bool bSecondPasswordVisible = SecondSize &&
		SecondSize->GetVisibility() != ESlateVisibility::Collapsed;
	Check((bServerListVisible ? 1 : 0) + (bDialogVisible ? 1 : 0) + (bSecondPasswordVisible ? 1 : 0) == 1,
		TEXT("exactly one of server list / connection dialog / second password should be visible"));

	// LXJ-732: live three-state readback of the visible panel buttons. The static checks above prove
	// the configured FButtonStyle (Normal/Hovered/Pressed image + foreground). This block proves the
	// Slate button really switches to the Hovered/Pressed/Normal brush while the pointer enters / goes
	// down / leaves, and that a press released off the button does not fire OnClicked.
	FSlateApplication& SlateApp = FSlateApplication::Get();
	const FVector2D SavedCursorPos = SlateApp.GetCursorPos();
	int32 LiveButtonCount = 0;
	TArray<UButton*> LiveButtons;
	TArray<FString> LiveButtonNames;
	auto AddLiveButton = [&Find, &LiveButtons, &LiveButtonNames](const TCHAR* ButtonName)
	{
		if (UButton* Button = Cast<UButton>(Find(ButtonName)))
		{
			if (Button->GetIsEnabled())
			{
				LiveButtons.Add(Button);
				LiveButtonNames.Add(FString(ButtonName));
			}
		}
	};
	if (bServerListVisible)
	{
		// The top buttons 游戏官网/账号注册 live on the connect-dialog canvas (LoginDialogCanvas inside
		// LoginDialogSize, L604-733), which is collapsed in the server-list state; only the two list
		// buttons are arranged here.
		AddLiveButton(TEXT("Button_ServerConnect"));
		AddLiveButton(TEXT("Button_ServerExit"));
		// LXJ-737: the four row buttons are enabled and arranged too; include them in the live-state readback.
		for (int32 Row = 0; Row < 4; ++Row)
		{
			AddLiveButton(*FString::Printf(TEXT("ServerRow%dButton"), Row));
		}
	}
	else if (bDialogVisible)
	{
		AddLiveButton(TEXT("Button_Site"));
		AddLiveButton(TEXT("Button_Register"));
		AddLiveButton(TEXT("Button_Login"));
	}
	else if (bSecondPasswordVisible)
	{
		for (int32 Digit = 0; Digit <= 9; ++Digit)
		{
			AddLiveButton(*FString::Printf(TEXT("SecondPasswordKey%d"), Digit));
		}
		AddLiveButton(TEXT("SecondPasswordKeyDelete"));
		AddLiveButton(TEXT("SecondPasswordKeyConfirm"));
		AddLiveButton(TEXT("SecondPasswordKeyClose"));
	}
	const int32 SavedSecondPasswordLen = SecondPasswordCode().Len();
	Check(LiveButtons.Num() > 0, TEXT("live-state: no enabled button in the current panel state"));
	const TSet<FKey> NoButtons;
	const TSet<FKey> LeftButtonDown = {EKeys::LeftMouseButton};
	const FModifierKeysState NoModifiers;
	for (int32 ButtonIndex = 0; ButtonIndex < LiveButtons.Num(); ++ButtonIndex)
	{
		UButton* Button = LiveButtons[ButtonIndex];
		const FString& ButtonName = LiveButtonNames[ButtonIndex];
		TSharedPtr<SButton> SlateButton = StaticCastSharedPtr<SButton>(Button->GetCachedWidget());
		Check(SlateButton.IsValid(),
			FString::Printf(TEXT("live-state %s: Slate SButton not built"), *ButtonName));
		if (!SlateButton.IsValid())
		{
			continue;
		}
		const FButtonStyle& Style = Button->GetStyle();
		const FGeometry& Geometry = SlateButton->GetTickSpaceGeometry();
		const FVector2D LocalSize = Geometry.GetLocalSize();
		TSharedPtr<SWindow> Window = SlateApp.FindWidgetWindow(SlateButton.ToSharedRef());
		Check(Window.IsValid() && LocalSize.X >= 1.f && LocalSize.Y >= 1.f,
			FString::Printf(TEXT("live-state %s: not arranged or no window (%.1fx%.1f)"), *ButtonName, LocalSize.X, LocalSize.Y));
		if (!Window.IsValid() || LocalSize.X < 1.f || LocalSize.Y < 1.f)
		{
			continue;
		}
		const FVector2D Center = Geometry.GetAbsolutePositionAtCoordinates(FVector2D(0.5f, 0.5f));
		const FVector2D WindowPos = Window->GetPositionInScreen();
		const FVector2D Away = WindowPos + FVector2D(6.0, 6.0);
		auto MovePointerTo = [&SlateApp, &NoButtons, &NoModifiers](const FVector2D& Pos)
		{
			SlateApp.SetCursorPos(Pos);
			SlateApp.ProcessMouseMoveEvent(FPointerEvent(0, Pos, Pos, NoButtons, EKeys::Invalid, 0.0f, NoModifiers));
		};
		auto DescribeButtonState = [&SlateApp](const SButton& SlateButtonRef, const FButtonStyle& StyleRef) -> FString
		{
			FString BorderName = TEXT("other");
			if (SlateButtonRef.GetBorderImage() == &StyleRef.Normal)
			{
				BorderName = TEXT("Normal");
			}
			else if (SlateButtonRef.GetBorderImage() == &StyleRef.Hovered)
			{
				BorderName = TEXT("Hovered");
			}
			else if (SlateButtonRef.GetBorderImage() == &StyleRef.Pressed)
			{
				BorderName = TEXT("Pressed");
			}
			else if (SlateButtonRef.GetBorderImage() == &StyleRef.Disabled)
			{
				BorderName = TEXT("Disabled");
			}
			else if (SlateButtonRef.GetBorderImage() == nullptr)
			{
				BorderName = TEXT("null");
			}
			const TSharedPtr<FSlateUser> CursorUser = SlateApp.GetCursorUser();
			const int32 CaptorPathCount = CursorUser.IsValid() ? CursorUser->GetCaptorPaths().Num() : -1;
			bool bInLastPath = false;
			if (CursorUser.IsValid())
			{
				const FWeakWidgetPath LastPath = CursorUser->GetWidgetsUnderPointerLastEventByIndex().FindRef(0);
				bInLastPath = LastPath.IsValid() && LastPath.ContainsWidget(&SlateButtonRef);
			}
			const FVector2D CursorNow = SlateApp.GetCursorPos();
			return FString::Printf(TEXT("hovered=%d pressed=%d border=%s direct=%d captor=%d anycaptor=%d inlast=%d cursor=(%.0f,%.0f)"),
				SlateButtonRef.IsHovered() ? 1 : 0, SlateButtonRef.IsPressed() ? 1 : 0, *BorderName,
				(CursorUser.IsValid() && CursorUser->IsWidgetDirectlyUnderPointer(SlateButtonRef.AsShared(), 0)) ? 1 : 0,
				CaptorPathCount, SlateApp.HasAnyMouseCaptor() ? 1 : 0, bInLastPath ? 1 : 0, CursorNow.X, CursorNow.Y);
		};
		const FString BeforeMoveState = DescribeButtonState(*SlateButton, Style);
		MovePointerTo(Away);
		Check(!SlateButton->IsHovered() && !SlateButton->IsPressed() && SlateButton->GetBorderImage() == &Style.Normal,
			FString::Printf(TEXT("live-state %s: normal state not shown before hover (%s; before-move %s; center=(%.0f,%.0f) away=(%.0f,%.0f))"),
				*ButtonName, *DescribeButtonState(*SlateButton, Style), *BeforeMoveState, Center.X, Center.Y, Away.X, Away.Y));
		MovePointerTo(Center);
		Check(SlateButton->IsHovered() && !SlateButton->IsPressed() && SlateButton->GetBorderImage() == &Style.Hovered,
			FString::Printf(TEXT("live-state %s: hover state not shown on pointer enter"), *ButtonName));
		SlateApp.SetCursorPos(Center);
		SlateApp.ProcessMouseButtonDownEvent(Window->GetNativeWindow(),
			FPointerEvent(0, Center, Center, LeftButtonDown, EKeys::LeftMouseButton, 0.0f, NoModifiers));
		Check(SlateButton->IsPressed() && SlateButton->GetBorderImage() == &Style.Pressed,
			FString::Printf(TEXT("live-state %s: pressed state not shown on mouse down"), *ButtonName));
		MovePointerTo(Away);
		SlateApp.ProcessMouseButtonUpEvent(FPointerEvent(0, Away, Away, NoButtons, EKeys::LeftMouseButton, 0.0f, NoModifiers));
		Check(!SlateButton->IsPressed() && !SlateButton->IsHovered() && SlateButton->GetBorderImage() == &Style.Normal,
			FString::Printf(TEXT("live-state %s: normal state not restored after release off the button (%s; center=(%.0f,%.0f) away=(%.0f,%.0f))"),
				*ButtonName, *DescribeButtonState(*SlateButton, Style), Center.X, Center.Y, Away.X, Away.Y));
		++LiveButtonCount;
	}
	SlateApp.SetCursorPos(SavedCursorPos);
	SlateApp.ProcessMouseMoveEvent(FPointerEvent(0, SavedCursorPos, SavedCursorPos, NoButtons, EKeys::Invalid, 0.0f, NoModifiers));
	Check(SecondPasswordCode().Len() == SavedSecondPasswordLen,
		TEXT("live-state: hover/press readback changed the second password code"));
	const bool bServerListAfter = ServerListSize && ServerListSize->GetVisibility() != ESlateVisibility::Collapsed;
	const bool bDialogAfter = Box && Box->GetVisibility() != ESlateVisibility::Collapsed;
	const bool bSecondPasswordAfter = SecondSize && SecondSize->GetVisibility() != ESlateVisibility::Collapsed;
	Check(bServerListAfter == bServerListVisible && bDialogAfter == bDialogVisible && bSecondPasswordAfter == bSecondPasswordVisible,
		TEXT("live-state: hover/press readback changed the visible panel state"));

	if (Failures == 0)
	{
		const TCHAR* StateName = bServerListVisible ? TEXT("server-list")
			: (bDialogVisible ? TEXT("connect-dialog") : (bSecondPasswordVisible ? TEXT("second-password") : TEXT("none")));
		OutReport += FString::Printf(TEXT("INFO live-state buttons=%d state=%s\n"), LiveButtonCount, StateName);
		OutReport += FString::Printf(TEXT("INFO state %s; dialog 196x150 anchor (0.5,0.5) pos (0,-30); title 连接; labels 账号/密码 @y32/60; "),
			StateName);
		OutReport += TEXT("script face SimSun (/Game/UI/Login/Fonts/T_LoginScriptFont_Font, LXJ-737 substitute for 2002_EYA); ");
		const TCHAR* SaveCheckboxState = (SaveCheck && SaveCheck->IsChecked())
			? TEXT("checked (saved account restored)") : TEXT("unchecked");
		OutReport += TEXT("editboxes id(visible)/pwd(secret) @y31/59; buttons login enabled, cancel disabled; ");
		OutReport += FString::Printf(
			TEXT("top buttons 游戏官网/账号注册; 保存账号 checkbox %s (16x16 @24,86; label @43,84 IDDlg_N3); LoginBarTop/Bottom; "),
			SaveCheckboxState);
		OutReport += TEXT("LoginAgeBadge 94x119 @top-right (-28,23); ")
			TEXT("server list 251x389 centre (0,-50): title 服务器列表 @15,3; header 服务器名称 @98,34 120x23 (8.25pt); ")
			TEXT("rows 1 剑啸苍穹(新服) [yellow] / 2 群雄逐鹿 / 3 金戈铁马 / 4 卧虎藏龙; row text x 33/98, y 57+25i, 8.25pt; buttons 连接 40,350 75x19 / 退出 140,350 75x19; ");
		OutReport += FString::Printf(TEXT("second password 196x200 centre (0,-30): title 二级密码; prompt 请输入二级密码。(-390,215 998x20); ")
			TEXT("warnings 二级密码仅用于游戏内， / 官方不会以任何形式要求玩家在“任何网页”中输入二级密码！; ")
			TEXT("keypad UButton.OnClicked 4 2 3 / 5 8 1 / 9 7 6 (installed client runtime order) + 0(wide @31,140 86x20)/删除(@131,140 37x20)/确认(@101,173 67x19)/close(@175,0 21x19 no caption); atlas plates 251x389 / 196x110+196x100; masked display len=%d\n"),
			SecondPasswordCode().Len());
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

// LXJ-737: tri-state pointer commands for the batch screenshot table. SlateInspectorToolset.Click
// (FSlateApplication::SimulateClick) sends mouse-down and mouse-up back to back and offers no
// press-and-hold entry point, so the "pressed" screenshot needs a down/up split of the same
// FSlateApplication events the live-state readback above already uses.
static void LoginAppendTriStateLine(const FString& Line)
{
	const FString Path = FPaths::ProjectSavedDir() / TEXT("scratch/login_tristate.txt");
	FString Existing;
	FFileHelper::LoadFileToString(Existing, *Path);
	Existing += Line;
	Existing += TEXT("\n");
	FFileHelper::SaveStringToFile(Existing, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] %s"), *Line);
}

static void LoginRunPanelTriState(const TCHAR* Mode, const TCHAR* Name, UWorld* World)
{
	FString Line = FString::Printf(TEXT("TRISTATE mode=%s name=%s "), Mode, Name);
	auto FailWith = [&Line](const TCHAR* Reason)
	{
		Line += FString::Printf(TEXT("result=FAIL reason=%s"), Reason);
		LoginAppendTriStateLine(Line);
	};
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
		FailWith(TEXT("no-login-widget"));
		return;
	}
	UButton* Button = Cast<UButton>(Panel->GetWidgetFromName(FName(Name)));
	if (!Button)
	{
		FailWith(TEXT("no-button"));
		return;
	}
	TSharedPtr<SButton> SlateButton = StaticCastSharedPtr<SButton>(Button->GetCachedWidget());
	if (!SlateButton.IsValid())
	{
		FailWith(TEXT("no-slate-button"));
		return;
	}
	const FButtonStyle& Style = Button->GetStyle();
	const FGeometry& Geometry = SlateButton->GetTickSpaceGeometry();
	const FVector2D LocalSize = Geometry.GetLocalSize();
	FSlateApplication& SlateApp = FSlateApplication::Get();
	TSharedPtr<SWindow> Window = SlateApp.FindWidgetWindow(SlateButton.ToSharedRef());
	if (!Window.IsValid() || LocalSize.X < 1.f || LocalSize.Y < 1.f)
	{
		FailWith(TEXT("not-arranged"));
		return;
	}
	const FVector2D Center = Geometry.GetAbsolutePositionAtCoordinates(FVector2D(0.5f, 0.5f));
	const FVector2D WindowPos = Window->GetPositionInScreen();
	const FVector2D Away = WindowPos + FVector2D(6.0, 6.0);
	const TSet<FKey> NoButtons;
	const TSet<FKey> LeftButtonDown = {EKeys::LeftMouseButton};
	const FModifierKeysState NoModifiers;
	auto MovePointerTo = [&SlateApp, &NoButtons, &NoModifiers](const FVector2D& Pos)
	{
		SlateApp.SetCursorPos(Pos);
		SlateApp.ProcessMouseMoveEvent(FPointerEvent(0, Pos, Pos, NoButtons, EKeys::Invalid, 0.0f, NoModifiers));
	};
	const FString ModeName(Mode);
	if (ModeName == TEXT("park"))
	{
		MovePointerTo(Away);
	}
	else if (ModeName == TEXT("hover"))
	{
		MovePointerTo(Away);
		MovePointerTo(Center);
	}
	else if (ModeName == TEXT("down"))
	{
		MovePointerTo(Away);
		MovePointerTo(Center);
		SlateApp.SetCursorPos(Center);
		SlateApp.ProcessMouseButtonDownEvent(Window->GetNativeWindow(),
			FPointerEvent(0, Center, Center, LeftButtonDown, EKeys::LeftMouseButton, 0.0f, NoModifiers));
	}
	else if (ModeName == TEXT("up"))
	{
		MovePointerTo(Away);
		SlateApp.ProcessMouseButtonUpEvent(FPointerEvent(0, Away, Away, NoButtons, EKeys::LeftMouseButton, 0.0f, NoModifiers));
	}
	else if (ModeName == TEXT("click"))
	{
		// One full press+release at the button center (down and up on the same point), so the
		// UButton OnClicked path really fires. Dispatches the same FSlateApplication events a
		// real mouse click produces; used only by the LXJ-737 panel traversal.
		MovePointerTo(Away);
		MovePointerTo(Center);
		SlateApp.SetCursorPos(Center);
		SlateApp.ProcessMouseButtonDownEvent(Window->GetNativeWindow(),
			FPointerEvent(0, Center, Center, LeftButtonDown, EKeys::LeftMouseButton, 0.0f, NoModifiers));
		SlateApp.ProcessMouseButtonUpEvent(FPointerEvent(0, Center, Center, NoButtons, EKeys::LeftMouseButton, 0.0f, NoModifiers));
	}
	else if (ModeName != TEXT("state"))
	{
		FailWith(TEXT("bad-mode"));
		return;
	}
	FString BorderName = TEXT("other");
	if (SlateButton->GetBorderImage() == &Style.Normal)
	{
		BorderName = TEXT("Normal");
	}
	else if (SlateButton->GetBorderImage() == &Style.Hovered)
	{
		BorderName = TEXT("Hovered");
	}
	else if (SlateButton->GetBorderImage() == &Style.Pressed)
	{
		BorderName = TEXT("Pressed");
	}
	else if (SlateButton->GetBorderImage() == &Style.Disabled)
	{
		BorderName = TEXT("Disabled");
	}
	else if (SlateButton->GetBorderImage() == nullptr)
	{
		BorderName = TEXT("null");
	}
	UWidget* ServerSize = Panel->GetWidgetFromName(TEXT("ServerListSize"));
	UWidget* LoginSize = Panel->GetWidgetFromName(TEXT("LoginDialogSize"));
	UWidget* SecondSize = Panel->GetWidgetFromName(TEXT("SecondPasswordSize"));
	const bool bServerVisible = ServerSize && ServerSize->GetVisibility() != ESlateVisibility::Collapsed;
	const bool bLoginVisible = LoginSize && LoginSize->GetVisibility() != ESlateVisibility::Collapsed;
	const bool bSecondVisible = SecondSize && SecondSize->GetVisibility() != ESlateVisibility::Collapsed;
	const TCHAR* PanelName = bServerVisible ? TEXT("server-list")
		: (bLoginVisible ? TEXT("login-dialog") : (bSecondVisible ? TEXT("second-password") : TEXT("none")));
	const TSharedPtr<FSlateUser> CursorUser = SlateApp.GetCursorUser();
	const int32 CaptorPathCount = CursorUser.IsValid() ? CursorUser->GetCaptorPaths().Num() : -1;
	bool bInLastPath = false;
	if (CursorUser.IsValid())
	{
		const FWeakWidgetPath LastPath = CursorUser->GetWidgetsUnderPointerLastEventByIndex().FindRef(0);
		bInLastPath = LastPath.IsValid() && LastPath.ContainsWidget(SlateButton.Get());
	}
	const FVector2D CursorNow = SlateApp.GetCursorPos();
	Line += FString::Printf(
		TEXT("panel=%s enabled=%d center=(%.0f,%.0f) away=(%.0f,%.0f) hovered=%d pressed=%d border=%s direct=%d captor=%d inlast=%d cursor=(%.0f,%.0f) result=OK"),
		PanelName, Button->GetIsEnabled() ? 1 : 0, Center.X, Center.Y, Away.X, Away.Y,
		SlateButton->IsHovered() ? 1 : 0, SlateButton->IsPressed() ? 1 : 0, *BorderName,
		(CursorUser.IsValid() && CursorUser->IsWidgetDirectlyUnderPointer(SlateButton.ToSharedRef(), 0)) ? 1 : 0,
		CaptorPathCount, bInLastPath ? 1 : 0, CursorNow.X, CursorNow.Y);
	LoginAppendTriStateLine(Line);
}

static void LoginTriParkArgs(const TArray<FString>& Args, UWorld* World)
{
	LoginRunPanelTriState(TEXT("park"), Args.Num() > 0 ? *Args[0] : TEXT(""), World);
}

static void LoginTriHoverArgs(const TArray<FString>& Args, UWorld* World)
{
	LoginRunPanelTriState(TEXT("hover"), Args.Num() > 0 ? *Args[0] : TEXT(""), World);
}

static void LoginTriDownArgs(const TArray<FString>& Args, UWorld* World)
{
	LoginRunPanelTriState(TEXT("down"), Args.Num() > 0 ? *Args[0] : TEXT(""), World);
}

static void LoginTriUpArgs(const TArray<FString>& Args, UWorld* World)
{
	LoginRunPanelTriState(TEXT("up"), Args.Num() > 0 ? *Args[0] : TEXT(""), World);
}

static void LoginTriStateArgs(const TArray<FString>& Args, UWorld* World)
{
	LoginRunPanelTriState(TEXT("state"), Args.Num() > 0 ? *Args[0] : TEXT(""), World);
}

static void LoginTriClickArgs(const TArray<FString>& Args, UWorld* World)
{
	LoginRunPanelTriState(TEXT("click"), Args.Num() > 0 ? *Args[0] : TEXT(""), World);
}

static FAutoConsoleCommandWithWorldAndArgs GLoginPanelTriParkCommand(
	TEXT("LingXuJie.LoginPanelTriPark"),
	TEXT("Move the pointer off a login UMG button and record its normal state. Arg: <WidgetName>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&LoginTriParkArgs));

static FAutoConsoleCommandWithWorldAndArgs GLoginPanelTriHoverCommand(
	TEXT("LingXuJie.LoginPanelTriHover"),
	TEXT("Hover a login UMG button and record its Slate state. Arg: <WidgetName>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&LoginTriHoverArgs));

static FAutoConsoleCommandWithWorldAndArgs GLoginPanelTriDownCommand(
	TEXT("LingXuJie.LoginPanelTriDown"),
	TEXT("Press a login UMG button and keep the mouse down. Arg: <WidgetName>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&LoginTriDownArgs));

static FAutoConsoleCommandWithWorldAndArgs GLoginPanelTriUpCommand(
	TEXT("LingXuJie.LoginPanelTriUp"),
	TEXT("Release a held login UMG button off the button. Arg: <WidgetName>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&LoginTriUpArgs));

static FAutoConsoleCommandWithWorldAndArgs GLoginPanelTriStateCommand(
	TEXT("LingXuJie.LoginPanelTriState"),
	TEXT("Record the current Slate state of a login UMG button. Arg: <WidgetName>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&LoginTriStateArgs));

static FAutoConsoleCommandWithWorldAndArgs GLoginPanelTriClickCommand(
	TEXT("LingXuJie.LoginPanelTriClick"),
	TEXT("Send press+release at the center of a login UMG button. Arg: <WidgetName>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&LoginTriClickArgs));

FReply ULXJLoginWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	// LXJ-562: the second-password keypad is now UButton.OnClicked (the buttons consume their own
	// press and call the OnSecondPassword* handlers), so this native hook only handles the dialog drag.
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
