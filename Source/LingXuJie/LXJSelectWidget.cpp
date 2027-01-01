#include "LXJSelectWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "HAL/IConsoleManager.h"
#include "LXJCreationWidget.h"
#include "LXJCharacterDef.h"
#include "LXJDialogDrag.h"
#include "LXJFlowSubsystem.h"
#include "LXJFrontEndModes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Styling/SlateTypes.h"

namespace
{
	const FLinearColor SelectPanelBack(0.03f, 0.04f, 0.06f, 0.86f);
	const FLinearColor SelectPanelDim(0.55f, 0.60f, 0.70f, 0.60f);

	// LXJ-521: the fixed client's select dialog, Image/InterfaceScript/CharSelectDlg.bin, decoded by
	// Tools/prepare_char_select_ui.py into Assets/UI/char_select/char_select_layout.json. Page 0 of the
	// atlas is /Game/UI/CharMake/T_CharMakeAtlas (Image/2D/1.tif, 1024x1024, alpha in the 4th channel).
	constexpr float SelectAtlasSize = 1024.f;
	const FBox2D DialogPlateRect(FVector2D(505.f, 0.f), FVector2D(701.f, 345.f));
	const FBox2D HeaderLeftRect(FVector2D(928.f, 88.f), FVector2D(974.f, 107.f));
	const FBox2D HeaderRightRect(FVector2D(943.f, 128.f), FVector2D(989.f, 147.f));
	const FBox2D SelectButtonNormal(FVector2D(702.f, 267.f), FVector2D(848.f, 286.f));
	const FBox2D SelectButtonOver(FVector2D(702.f, 286.f), FVector2D(848.f, 305.f));
	const FBox2D SelectButtonPress(FVector2D(702.f, 305.f), FVector2D(848.f, 324.f));
	// #BTNTEXT colours: 225,225,225 for create/delete/logout and 225,225,0 for connect.
	const FLinearColor ScriptInk(225.f / 255.f, 225.f / 255.f, 225.f / 255.f, 1.f);
	const FLinearColor ScriptYellow(225.f / 255.f, 225.f / 255.f, 0.f, 1.f);

	FSlateBrush SelectMakeAtlasBrush(UTexture2D* Atlas, const FBox2D& Rect)
	{
		FSlateBrush Brush;
		Brush.SetResourceObject(Atlas);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.ImageSize = FVector2D(Rect.GetSize());
		Brush.SetUVRegion(FBox2D(FVector2D(Rect.Min.X / SelectAtlasSize, Rect.Min.Y / SelectAtlasSize),
			FVector2D(Rect.Max.X / SelectAtlasSize, Rect.Max.Y / SelectAtlasSize)));
		return Brush;
	}

	UImage* SelectMakeAtlasImage(UWidgetTree* Tree, UTexture2D* Atlas, const FBox2D& Rect, FName WidgetName)
	{
		UImage* Image = Tree->ConstructWidget<UImage>(UImage::StaticClass(), WidgetName);
		Image->SetBrush(SelectMakeAtlasBrush(Atlas, Rect));
		Image->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Image;
	}

	// LXJ-777: reference 05 shows the same two login bars as the login/creation screens: 1024x128
	// textures drawn 1:1, centred horizontally ((W-1024)/2) and wrapped at the screen edges, bottom
	// bar = publisher-logo texture.  Slate Horizontal tiling repeats the texture at its native pixel
	// width (ElementBatcher.cpp: HorizontalTiling = LocalSize.X / TextureWidth, TextureWidth =
	// texture ActualSize); the tile origin is the widget's left edge, which starts one texture width
	// left of the centred bar (anchor 0.5, Left = -1536).
	UImage* SelectMakeTiledBarImage(UWidgetTree* Tree, UTexture2D* Texture, FName WidgetName)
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

	UTextBlock* MakeSelectText(UWidgetTree* Tree, const FString& Text, const FLinearColor& Color, int32 Size,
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

	void SelectPlace(UCanvasPanel* Canvas, UWidget* Child, float X, float Y, float Width, float Height)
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

	FButtonStyle MakeSelectButtonStyle(UTexture2D* Atlas)
	{
		FButtonStyle Style = FButtonStyle::GetDefault();
		if (Atlas)
		{
			Style.SetNormal(SelectMakeAtlasBrush(Atlas, SelectButtonNormal));
			Style.SetHovered(SelectMakeAtlasBrush(Atlas, SelectButtonOver));
			Style.SetPressed(SelectMakeAtlasBrush(Atlas, SelectButtonPress));
			Style.SetDisabled(SelectMakeAtlasBrush(Atlas, SelectButtonNormal));
		}
		else
		{
			Style.SetNormal(FSlateColorBrush(FLinearColor(0.10f, 0.11f, 0.14f, 0.90f)));
			Style.SetHovered(FSlateColorBrush(FLinearColor(0.22f, 0.19f, 0.14f, 0.96f)));
			Style.SetPressed(FSlateColorBrush(FLinearColor(0.34f, 0.27f, 0.14f, 1.f)));
			Style.SetDisabled(FSlateColorBrush(FLinearColor(0.07f, 0.07f, 0.09f, 0.60f)));
		}
		Style.SetDisabledForeground(FSlateColor(SelectPanelDim));
		return Style;
	}

	UButton* MakeSelectButton(UWidgetTree* Tree, UTexture2D* Atlas, const FString& Caption, int32 FontSize,
		const FLinearColor& TextColor, FName WidgetName, FName TextName, UTextBlock** OutText,
		bool bLeftAlign = false)
	{
		ULXJPanelButton* Button = Tree->ConstructWidget<ULXJPanelButton>(ULXJPanelButton::StaticClass(), WidgetName);
		Button->SetStyle(MakeSelectButtonStyle(Atlas));
		UTextBlock* Label = MakeSelectText(Tree, Caption, TextColor, FontSize, TextName);
		Label->SetJustification(bLeftAlign ? ETextJustify::Left : ETextJustify::Center);
		Button->SetContent(Label);
		if (bLeftAlign)
		{
			// Slot names use the client's #TEXTXY 6 4 offset inside the 146x19 plate.
			if (UButtonSlot* ContentSlot = Cast<UButtonSlot>(Button->GetContentSlot()))
			{
				ContentSlot->SetPadding(FMargin(6.f, 0.f, 0.f, 0.f));
			}
		}
		if (OutText)
		{
			*OutText = Label;
		}
		return Button;
	}

	// LXJ-782: reference CCharSelect::Process latches m_pDoublcClickedPlayer and calls
	// SetDisablePick(TRUE), which disables the whole select dialog until the character reaches
	// Motion_SelAfterstop and the client enters the world. The panel mirrors that: while the game
	// mode holds the pending enter, every button click is ignored.
	bool IsSelectEnterPending(const UObject* Context)
	{
		const UWorld* World = Context ? Context->GetWorld() : nullptr;
		const ALXJSelectGameMode* SelectMode = World ? Cast<ALXJSelectGameMode>(World->GetAuthGameMode()) : nullptr;
		return SelectMode && SelectMode->IsSelectEnterPending();
	}
}

TSharedRef<SWidget> ULXJSelectWidget::RebuildWidget()
{
	BuildTree();
	return Super::RebuildWidget();
}

void ULXJSelectWidget::NativeConstruct()
{
	Super::NativeConstruct();
	// LXJ-718: the select scene is up; the offline front-end machine leaves Boot / stays in CharacterSelect.
	if (ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer()))
	{
		Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::SelectSceneReady, TEXT("ULXJSelectWidget::NativeConstruct"));
	}
	RefreshFromFlow();
}

void ULXJSelectWidget::BuildTree()
{
	if (!WidgetTree || WidgetTree->RootWidget)
	{
		return;
	}

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), FName(TEXT("SelectRoot")));
	Root->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	WidgetTree->RootWidget = Root;

	UTexture2D* Atlas = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_CharMakeAtlas.T_CharMakeAtlas"));

	// LXJ-777: login bars behind the dialog (reference 05 has them at the top and bottom of the screen).
	if (UTexture2D* BarTopTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarTop.T_LoginBarTop")))
	{
		UImage* BarTop = SelectMakeTiledBarImage(WidgetTree, BarTopTexture, FName(TEXT("LoginBarTop")));
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarTop))
		{
			BarSlot->SetAnchors(FAnchors(0.5f, 0.f, 1.f, 0.f));
			BarSlot->SetOffsets(FMargin(-1536.f, 0.f, -2560.f, 128.f));
		}
	}
	// LXJ-784: the bottom bar is composed like the fixed client (orig5 / reference 01/05/07):
	// the plain pattern bar (T_LoginBarBottom, login_bar_bm_1024.tif, no logos) is tiled across
	// the whole width with the tile origin at -816 (W/2 - 1536), and the publisher-logo bar
	// (T_LoginBarBottomLogo) is drawn 1:1 centred on top ((W-1024)/2 = 208 at 1440; measured on
	// orig5: white logo columns 423..523 / 793..1034 = texture 214..315 / 585..826 + 208, and
	// nothing at x < 423 — the left margin matches the plain texture tail 816..1024).  Tiling the
	// logo texture itself wrapped its right edge (texture 816..826 = the eyasoft tail) onto screen
	// x 0..10 as white fragments (LXJ-777 regression, visible bottom-left on login/char-make/select).
	if (UTexture2D* BarBottomTileTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarBottom.T_LoginBarBottom")))
	{
		UImage* BarBottomTile = SelectMakeTiledBarImage(WidgetTree, BarBottomTileTexture,
			FName(TEXT("LoginBarBottomTile")));
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarBottomTile))
		{
			BarSlot->SetAnchors(FAnchors(0.5f, 1.f, 1.f, 1.f));
			BarSlot->SetOffsets(FMargin(-1536.f, -128.f, -2560.f, 128.f));
		}
	}
	if (UTexture2D* BarBottomTexture = LoadObject<UTexture2D>(nullptr,
		TEXT("/Game/UI/CharMake/T_LoginBarBottomLogo.T_LoginBarBottomLogo")))
	{
		UImage* BarBottom = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(),
			FName(TEXT("LoginBarBottom")));
		FSlateBrush Brush;
		Brush.SetResourceObject(BarBottomTexture);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.ImageSize = FVector2D(1024.f, 128.f);
		BarBottom->SetBrush(Brush);
		BarBottom->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		if (UCanvasPanelSlot* BarSlot = Root->AddChildToCanvas(BarBottom))
		{
			BarSlot->SetAnchors(FAnchors(0.5f, 1.f));
			BarSlot->SetAlignment(FVector2D(0.5f, 1.f));
			BarSlot->SetPosition(FVector2D(0.f, 0.f));
			BarSlot->SetSize(FVector2D(1024.f, 128.f));
			BarSlot->SetAutoSize(false);
		}
	}

	// LXJ-588: CharSelectDlg.bin #POINT 827 0 197 345 starts at y=0 and #OFFSET -15 90 -> the 197x345
	// dialog is anchored top-right at (-15, +90) in content space, same as the creation dialog.  Reference
	// 05 shows the panel at the top-right (window top ~116); the old bottom-right (1,1)/(-15,-90) reading
	// was an unproven inference that put it at y~465.
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), FName(TEXT("SelectDialogSize")));
	Box->SetWidthOverride(197.f);
	Box->SetHeightOverride(345.f);
	Box->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	if (UCanvasPanelSlot* DialogSlot = Root->AddChildToCanvas(Box))
	{
		DialogSlot->SetAnchors(FAnchors(1.f, 0.f));
		DialogSlot->SetAlignment(FVector2D(1.f, 0.f));
		DialogSlot->SetPosition(FVector2D(-15.f, 90.f));
		DialogSlot->SetSize(FVector2D(197.f, 345.f));
		DialogSlot->SetAutoSize(false);
	}

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),
		FName(TEXT("SelectDialogCanvas")));
	Canvas->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Box->AddChild(Canvas);

	// #BASICIMAGE (0 505 0 701 345) = atlas rect (505,0)-(701,345).
	if (Atlas)
	{
		SelectPlace(Canvas, SelectMakeAtlasImage(WidgetTree, Atlas, DialogPlateRect, FName(TEXT("SelectDialogBack"))),
			0.f, 0.f, 197.f, 345.f);
	}
	else
	{
		UBorder* Fallback = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), FName(TEXT("SelectDialogBack")));
		Fallback->SetBrushColor(SelectPanelBack);
		Fallback->SetPadding(FMargin(0.f));
		Fallback->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		SelectPlace(Canvas, Fallback, 0.f, 0.f, 197.f, 345.f);
	}

	// LXJ-525: #CAPTIONRECT 0 0 197 19 + #MOVEABLE 1: transparent visible hit target over the caption;
	// the UUserWidget NativeOnMouse* handlers (below) move the dialog slot while it is dragged.
	{
		UImage* DragHandle = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(),
			FName(TEXT("SelectDialogDrag")));
		DragHandle->SetBrush(FSlateColorBrush(FLinearColor::Transparent));
		DragHandle->SetVisibility(ESlateVisibility::Visible);
		SelectPlace(Canvas, DragHandle, 0.f, 0.f, 197.f, 19.f);
	}

	// Title $STATIC (15,3) #TEXT 171 = 选择角色, #FONTIDX 2, white with a (1,1) shadow.
	UTextBlock* Title = MakeSelectText(WidgetTree, TEXT("选择角色"), ScriptInk, 13, FName(TEXT("SelectTitle")));
	Title->SetJustification(ETextJustify::Left);
	SelectPlace(Canvas, Title, 15.f, 3.f, 180.f, 16.f);

	// Header label $STATIC (67,107,61,11) #TEXT 27 = 选择角色, flanked by two static images.
	UTextBlock* HeaderLabel = MakeSelectText(WidgetTree, TEXT("选择角色"), ScriptInk, 11,
		FName(TEXT("SelectHeaderLabel")));
	HeaderLabel->SetJustification(ETextJustify::Center);
	SelectPlace(Canvas, HeaderLabel, 67.f, 107.f, 61.f, 11.f);
	if (Atlas)
	{
		SelectPlace(Canvas, SelectMakeAtlasImage(WidgetTree, Atlas, HeaderLeftRect, FName(TEXT("SelectHeaderLeft"))),
			14.f, 103.f, 46.f, 19.f);
		SelectPlace(Canvas, SelectMakeAtlasImage(WidgetTree, Atlas, HeaderRightRect, FName(TEXT("SelectHeaderRight"))),
			136.f, 103.f, 46.f, 19.f);
	}

	// Buttons ($BTN): create 26 at (24,37), delete 28 at (24,62), connect 29 (yellow) at (24,270),
	// logout 30 at (24,295); all 146x19 with the atlas normal/over/press rects (702,267..848,324).
	UTextBlock* CreateText = nullptr;
	UButton* Create = MakeSelectButton(WidgetTree, Atlas, TEXT("创建角色"), 11, ScriptInk,
		FName(TEXT("Button_Create")), FName(TEXT("CreateText")), &CreateText);
	Create->OnClicked.AddDynamic(this, &ULXJSelectWidget::OnCreateClicked);
	CreateButton = Create;
	SelectPlace(Canvas, Create, 24.f, 37.f, 146.f, 19.f);

	UTextBlock* DeleteText = nullptr;
	UButton* Delete = MakeSelectButton(WidgetTree, Atlas, TEXT("删除角色"), 11, ScriptInk,
		FName(TEXT("Button_Delete")), FName(TEXT("DeleteText")), &DeleteText);
	// LXJ-566: enabled while a slot is selected. The first click asks with the fixed message 12
	// (确定要删除该角色吗？) and the second click deletes; RefreshFromFlow owns the enabled state.
	Delete->OnClicked.AddDynamic(this, &ULXJSelectWidget::OnDeleteClicked);
	DeleteButton = Delete;
	DeleteLabel = DeleteText;
	SelectPlace(Canvas, Delete, 24.f, 62.f, 146.f, 19.f);

	// Five $PUSHUPBTN character-slot buttons at (24, 130/155/180/205/230), 146x19. Their captions
	// are the local roster names (LXJ-566); empty slots stay disabled. RefreshFromFlow owns state.
	const float SlotY[5] = { 130.f, 155.f, 180.f, 205.f, 230.f };
	for (int32 Index = 0; Index < 5; ++Index)
	{
		UTextBlock* SlotText = nullptr;
		UButton* SlotButton = MakeSelectButton(WidgetTree, Atlas, FString(), 10, ScriptInk,
			FName(*FString::Printf(TEXT("Button_Slot%d"), Index)),
			FName(*FString::Printf(TEXT("SlotText%d"), Index)), &SlotText, true);
		if (Index == 0)
		{
			SlotButton->OnClicked.AddDynamic(this, &ULXJSelectWidget::OnSlot0Clicked);
		}
		else if (Index == 1)
		{
			SlotButton->OnClicked.AddDynamic(this, &ULXJSelectWidget::OnSlot1Clicked);
		}
		else if (Index == 2)
		{
			SlotButton->OnClicked.AddDynamic(this, &ULXJSelectWidget::OnSlot2Clicked);
		}
		else if (Index == 3)
		{
			SlotButton->OnClicked.AddDynamic(this, &ULXJSelectWidget::OnSlot3Clicked);
		}
		else
		{
			SlotButton->OnClicked.AddDynamic(this, &ULXJSelectWidget::OnSlot4Clicked);
		}
		SlotButtons.Add(SlotButton);
		SlotTexts.Add(SlotText);
		SelectPlace(Canvas, SlotButton, 24.f, SlotY[Index], 146.f, 19.f);
	}

	UTextBlock* ConnectText = nullptr;
	UButton* Connect = MakeSelectButton(WidgetTree, Atlas, TEXT("连接"), 11, ScriptYellow,
		FName(TEXT("Button_Connect")), FName(TEXT("ConnectText")), &ConnectText);
	Connect->OnClicked.AddDynamic(this, &ULXJSelectWidget::OnConnectClicked);
	SelectPlace(Canvas, Connect, 24.f, 270.f, 146.f, 19.f);

	UTextBlock* LogoutText = nullptr;
	UButton* Logout = MakeSelectButton(WidgetTree, Atlas, TEXT("注销"), 11, ScriptInk,
		FName(TEXT("Button_Logout")), FName(TEXT("LogoutText")), &LogoutText);
	Logout->OnClicked.AddDynamic(this, &ULXJSelectWidget::OnLogoutClicked);
	SelectPlace(Canvas, Logout, 24.f, 295.f, 146.f, 19.f);
}

void ULXJSelectWidget::RefreshFromFlow()
{
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	const int32 Count = Flow ? Flow->GetCharacterCount() : 0;
	const int32 SelectedIndex = Flow ? Flow->GetSelectedCharacterIndex() : INDEX_NONE;
	if (PendingDeleteIndex != INDEX_NONE && PendingDeleteIndex != SelectedIndex)
	{
		PendingDeleteIndex = INDEX_NONE;
	}
	// LXJ-782: row index = standpoint slot (reference StandingArrayNum / MT_FIRSTCHOSEBTN+standpoint);
	// an empty standpoint keeps its row blank and disabled.
	const int32 SelectedStandpoint = (Flow && Flow->HasCharacterDef())
		? static_cast<int32>(Flow->GetCharacterDef().Standpoint) : INDEX_NONE;
	for (int32 Index = 0; Index < SlotButtons.Num(); ++Index)
	{
		const FLXJCharacterDef* Definition = Flow ? Flow->GetCharacterAtStandpoint(Index) : nullptr;
		if (SlotButtons[Index])
		{
			SlotButtons[Index]->SetIsEnabled(Definition != nullptr);
		}
		if (SlotTexts.IsValidIndex(Index) && SlotTexts[Index])
		{
			SlotTexts[Index]->SetText(FText::FromString(Definition ? Definition->SelectSlotLabel() : FString()));
			// Local selected-slot affordance: the selected name uses the connect button's yellow.
			SlotTexts[Index]->SetColorAndOpacity(FSlateColor(Index == SelectedStandpoint ? ScriptYellow : ScriptInk));
		}
	}
	if (CreateButton)
	{
		CreateButton->SetIsEnabled(Count < ULXJFlowSubsystem::MaxCharacterSlots);
	}
	if (DeleteButton)
	{
		DeleteButton->SetIsEnabled(SelectedIndex != INDEX_NONE);
	}
	if (DeleteLabel)
	{
		const bool bConfirm = PendingDeleteIndex != INDEX_NONE && PendingDeleteIndex == SelectedIndex;
		DeleteLabel->SetText(FText::FromString(bConfirm ? TEXT("确定要删除该角色吗？") : TEXT("删除角色")));
		DeleteLabel->SetColorAndOpacity(FSlateColor(SelectedIndex != INDEX_NONE ? ScriptInk : SelectPanelDim));
	}
	// Keep the existing readback line (LXJ-497): tests/log checks look for has_def= and name=.
	const bool bHasDefinition = Flow && Flow->HasCharacterDef();
	const FString CharacterName = bHasDefinition ? Flow->GetCharacterDef().Name : FString(TEXT("-"));
	const int32 CharacterLevel = bHasDefinition ? Flow->GetCharacterDef().Level : 0;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT_PROMPT: has_def=%d name=%s count=%d selected=%d level=%d"),
		bHasDefinition ? 1 : 0, *CharacterName, Count, SelectedIndex, CharacterLevel);
}

void ULXJSelectWidget::OnCreateClicked()
{
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	if (!Flow)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: button create ignored (no flow subsystem)"));
		return;
	}
	if (IsSelectEnterPending(this))
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: button create ignored (enter pending)"));
		return;
	}
	if (Flow->GetCharacterCount() >= ULXJFlowSubsystem::MaxCharacterSlots)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: create ignored (roster full %d/%d)"),
			Flow->GetCharacterCount(), ULXJFlowSubsystem::MaxCharacterSlots);
		return;
	}
	PendingDeleteIndex = INDEX_NONE;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: button create -> character creation"));
	Flow->StartCharMake();
}

void ULXJSelectWidget::OnConnectClicked()
{
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	if (!Flow || !Flow->HasCharacterDef())
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: connect ignored (no committed character)"));
		return;
	}
	if (IsSelectEnterPending(this))
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: connect ignored (enter pending)"));
		return;
	}
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: connect -> world"));
	Flow->EnterWorld();
}

void ULXJSelectWidget::OnLogoutClicked()
{
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	if (!Flow)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: button logout ignored (no flow subsystem)"));
		return;
	}
	if (IsSelectEnterPending(this))
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: button logout ignored (enter pending)"));
		return;
	}
	PendingDeleteIndex = INDEX_NONE;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: logout -> login"));
	Flow->BeginLogin();
}

void ULXJSelectWidget::SelectSlot(int32 Index)
{
	// LXJ-782: Index is the standpoint slot (row 0..4). The flow subsystem keeps a compact roster,
	// so the click maps the standpoint to its roster index for SelectCharacter while the seat index
	// handed to the motion state machine is the standpoint itself.
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	const FLXJCharacterDef* Definition = Flow ? Flow->GetCharacterAtStandpoint(Index) : nullptr;
	if (!Flow || !Definition)
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: slot %d clicked ignored (empty standpoint)"), Index);
		return;
	}
	if (IsSelectEnterPending(this))
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: slot %d clicked ignored (enter pending)"), Index);
		return;
	}
	const int32 RosterIndex = Flow->FindRosterIndexAtStandpoint(Index);
	PendingDeleteIndex = INDEX_NONE;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: slot %d clicked name=%s"), Index, *Definition->Name);
	if (RosterIndex != INDEX_NONE)
	{
		Flow->SelectCharacter(RosterIndex);
	}
	// LXJ-781: the click drives the SelN motion state machine even when the row already carried the
	// persisted UI highlight (reference SelectPlayer only ignores a click on the motion-selected seat).
	if (UWorld* World = GetWorld())
	{
		if (ALXJSelectGameMode* SelectMode = Cast<ALXJSelectGameMode>(World->GetAuthGameMode()))
		{
			SelectMode->NotifySelectRowClicked(Index);
		}
	}
	RefreshFromFlow();
}

void ULXJSelectWidget::OnSlot0Clicked() { SelectSlot(0); }
void ULXJSelectWidget::OnSlot1Clicked() { SelectSlot(1); }
void ULXJSelectWidget::OnSlot2Clicked() { SelectSlot(2); }
void ULXJSelectWidget::OnSlot3Clicked() { SelectSlot(3); }
void ULXJSelectWidget::OnSlot4Clicked() { SelectSlot(4); }

void ULXJSelectWidget::OnDeleteClicked()
{
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	if (!Flow || !Flow->HasCharacterDef())
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: delete ignored (no selected character)"));
		return;
	}
	if (IsSelectEnterPending(this))
	{
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: delete ignored (enter pending)"));
		return;
	}
	const int32 Index = Flow->GetSelectedCharacterIndex();
	const FString CharacterName = Flow->GetCharacterDef().Name;
	if (PendingDeleteIndex != Index)
	{
		if (!Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::DeleteRequested, TEXT("ULXJSelectWidget::OnDeleteClicked")))
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: delete confirm ignored (offline front-end state)"));
			return;
		}
		PendingDeleteIndex = Index;
		RefreshFromFlow();
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: delete confirm requested slot=%d name=%s"),
			Index, *CharacterName);
		return;
	}
	PendingDeleteIndex = INDEX_NONE;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: delete confirmed slot=%d name=%s"), Index, *CharacterName);
	Flow->DeleteSelectedCharacter();
	RefreshFromFlow();
}

int32 ULXJSelectWidget::RunPanelCheck(FString& OutReport)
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

	USizeBox* Box = Cast<USizeBox>(Find(TEXT("SelectDialogSize")));
	Check(Box != nullptr, TEXT("SelectDialogSize missing"));
	if (Box)
	{
		Check(FMath::IsNearlyEqual(Box->GetWidthOverride(), 197.f, 0.01f) &&
			FMath::IsNearlyEqual(Box->GetHeightOverride(), 345.f, 0.01f),
			FString::Printf(TEXT("dialog size %.0fx%.0f != 197x345"),
				Box->GetWidthOverride(), Box->GetHeightOverride()));
		if (UCanvasPanelSlot* DialogSlot = Cast<UCanvasPanelSlot>(Box->Slot))
		{
			const FAnchors Anchors = DialogSlot->GetAnchors();
			Check(FMath::IsNearlyEqual(Anchors.Minimum.X, 1.f, 0.001f) &&
				FMath::IsNearlyEqual(Anchors.Minimum.Y, 0.f, 0.001f) &&
				FMath::IsNearlyEqual(Anchors.Maximum.X, 1.f, 0.001f) &&
				FMath::IsNearlyEqual(Anchors.Maximum.Y, 0.f, 0.001f), TEXT("dialog not anchored top-right"));
			Check(DialogSlot->GetAlignment().Equals(FVector2D(1.f, 0.f), 0.01f), TEXT("dialog alignment != (1,0)"));
			Check(DialogSlot->GetPosition().Equals(FVector2D(-15.f, 90.f), 0.01f),
				FString::Printf(TEXT("dialog position %s != (-15,90)"), *DialogSlot->GetPosition().ToString()));
			Check(DialogSlot->GetSize().Equals(FVector2D(197.f, 345.f), 0.01f),
				FString::Printf(TEXT("dialog slot size %s != (197,345)"), *DialogSlot->GetSize().ToString()));
		}
		else
		{
			Check(false, TEXT("dialog slot is not a canvas slot"));
		}
	}

	UImage* BackImage = Cast<UImage>(Find(TEXT("SelectDialogBack")));
	Check(BackImage != nullptr && BackImage->GetBrush().GetResourceObject() != nullptr, TEXT("SelectDialogBack/atlas missing"));
	Check(Cast<UImage>(Find(TEXT("SelectHeaderLeft"))) != nullptr &&
		Cast<UImage>(Find(TEXT("SelectHeaderRight"))) != nullptr, TEXT("header images missing"));
	Check(TextOf(TEXT("SelectTitle")) == TEXT("选择角色"), TEXT("title text != 选择角色"));
	Check(TextOf(TEXT("SelectHeaderLabel")) == TEXT("选择角色"), TEXT("header label text != 选择角色"));

	UButton* Create = Cast<UButton>(Find(TEXT("Button_Create")));
	UButton* Delete = Cast<UButton>(Find(TEXT("Button_Delete")));
	UButton* Connect = Cast<UButton>(Find(TEXT("Button_Connect")));
	UButton* Logout = Cast<UButton>(Find(TEXT("Button_Logout")));
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	const int32 CharacterCount = Flow ? Flow->GetCharacterCount() : 0;
	const int32 SelectedIndex = Flow ? Flow->GetSelectedCharacterIndex() : INDEX_NONE;
	const bool bRosterFull = CharacterCount >= ULXJFlowSubsystem::MaxCharacterSlots;
	Check(Create && Create->GetIsEnabled() == !bRosterFull && TextOf(TEXT("CreateText")) == TEXT("创建角色"),
		TEXT("create button enabled state/text does not match the roster"));
	Check(Delete && Delete->GetIsEnabled() == (SelectedIndex != INDEX_NONE) &&
		TextOf(TEXT("DeleteText")) == TEXT("删除角色"),
		TEXT("delete button enabled state/text does not match the selected slot"));
	Check(Connect && Connect->GetIsEnabled() && TextOf(TEXT("ConnectText")) == TEXT("连接"),
		TEXT("connect button missing/disabled/text"));
	Check(Logout && Logout->GetIsEnabled() && TextOf(TEXT("LogoutText")) == TEXT("注销"),
		TEXT("logout button missing/disabled/text"));

	TArray<FString> SlotLabels;
	for (int32 Index = 0; Index < 5; ++Index)
	{
		UButton* SlotButton = Cast<UButton>(Find(*FString::Printf(TEXT("Button_Slot%d"), Index)));
		Check(SlotButton != nullptr, FString::Printf(TEXT("slot button %d missing"), Index));
		if (!SlotButton)
		{
			continue;
		}
		const FLXJCharacterDef* Definition = Flow ? Flow->GetCharacterAtStandpoint(Index) : nullptr;
		const FString ExpectedName = Definition ? Definition->SelectSlotLabel() : FString();
		const FString ActualName = TextOf(*FString::Printf(TEXT("SlotText%d"), Index));
		if (!ActualName.IsEmpty())
		{
			SlotLabels.Add(ActualName);
		}
		Check(SlotButton->GetIsEnabled() == (Definition != nullptr),
			FString::Printf(TEXT("slot %d enabled state does not match the roster"), Index));
		Check(ActualName == ExpectedName,
			FString::Printf(TEXT("slot %d text %s != %s"), Index, *ActualName, *ExpectedName));
	}

	if (Failures == 0)
	{
		OutReport += FString::Printf(
			TEXT("INFO dialog 197x345 anchor (1,0) pos (-15,90); title/header %s; create enabled=%d; delete enabled=%d; slots 5 count=%d selected=%d; labels=%s\n"),
			TEXT("选择角色"), Create->GetIsEnabled() ? 1 : 0, Delete->GetIsEnabled() ? 1 : 0,
			CharacterCount, SelectedIndex, *FString::Join(SlotLabels, TEXT(",")));
	}
	return Failures;
}

static void SelectRunPanelCheck(UWorld* World)
{
	FString Report;
	int32 Failures = 1;
	ULXJSelectWidget* Panel = nullptr;
	if (World)
	{
		if (ALXJSelectGameMode* GameMode = Cast<ALXJSelectGameMode>(World->GetAuthGameMode()))
		{
			Panel = GameMode->GetSelectPrompt();
		}
	}
	if (!Panel)
	{
		Report = TEXT("FAIL no select widget in the current world (start PIE on L_CharSelect)\n");
	}
	else
	{
		Failures = Panel->RunPanelCheck(Report);
	}
	const FString Summary = FString::Printf(TEXT("SELECT_PANEL: %s failures=%d\n%s"),
		Failures == 0 ? TEXT("PASS") : TEXT("FAIL"), Failures, *Report);
	const FString Path = FPaths::ProjectSavedDir() / TEXT("scratch/select_panel_check.txt");
	FFileHelper::SaveStringToFile(Summary, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	FString Flat = Summary;
	Flat.ReplaceInline(TEXT("\n"), TEXT(" | "));
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] %s"), *Flat);
}

static FAutoConsoleCommandWithWorld GSelectPanelCheckCommand(
	TEXT("LingXuJie.SelectPanelCheck"),
	TEXT("Verify the character-select UMG panel on L_CharSelect in PIE (debug check)."),
	FConsoleCommandWithWorldDelegate::CreateStatic(&SelectRunPanelCheck));

FReply ULXJSelectWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (!bDialogDragging && InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton &&
		LXJDialogDrag::IsUnderHandle(this, TEXT("SelectDialogDrag"), InMouseEvent))
	{
		if (UCanvasPanelSlot* DialogSlot = LXJDialogDrag::DialogSlot(this, TEXT("SelectDialogSize")))
		{
			bDialogDragging = true;
			DialogDragStartMouse = LXJDialogDrag::MouseLocal(InGeometry, InMouseEvent);
			DialogDragStartPosition = DialogSlot->GetPosition();
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: panel drag start pos=(%.1f,%.1f)"),
				DialogDragStartPosition.X, DialogDragStartPosition.Y);
			return FReply::Handled().CaptureMouse(TakeWidget());
		}
	}
	return Super::NativeOnMouseButtonDown(InGeometry, InMouseEvent);
}

FReply ULXJSelectWidget::NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (bDialogDragging)
	{
		if (UCanvasPanelSlot* DialogSlot = LXJDialogDrag::DialogSlot(this, TEXT("SelectDialogSize")))
		{
			const FVector2D Local = LXJDialogDrag::MouseLocal(InGeometry, InMouseEvent);
			const FVector2D Desired = DialogDragStartPosition + (Local - DialogDragStartMouse);
			DialogSlot->SetPosition(LXJDialogDrag::ClampPosition(InGeometry, DialogSlot, Desired));
		}
		return FReply::Handled();
	}
	return Super::NativeOnMouseMove(InGeometry, InMouseEvent);
}

FReply ULXJSelectWidget::NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	if (bDialogDragging && InMouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		bDialogDragging = false;
		if (UCanvasPanelSlot* DialogSlot = LXJDialogDrag::DialogSlot(this, TEXT("SelectDialogSize")))
		{
			const FVector2D Position = DialogSlot->GetPosition();
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT: panel drag end pos=(%.1f,%.1f)"),
				Position.X, Position.Y);
		}
		return FReply::Handled().ReleaseMouseCapture();
	}
	return Super::NativeOnMouseButtonUp(InGeometry, InMouseEvent);
}
