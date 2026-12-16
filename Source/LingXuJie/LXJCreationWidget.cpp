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
#include "Components/SizeBox.h"
#include "Components/SkeletalMeshComponent.h"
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
#include "LXJCharMakeTable.h"
#include "LXJFlowSubsystem.h"
#include "LXJFrontEndModes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Styling/SlateTypes.h"

namespace
{
	const FLinearColor PanelBack(0.03f, 0.04f, 0.06f, 0.86f);
	const FLinearColor PanelEdge(0.72f, 0.60f, 0.34f, 0.90f);
	const FLinearColor PanelGold(0.96f, 0.82f, 0.46f, 1.f);
	const FLinearColor PanelInk(0.90f, 0.92f, 0.96f, 1.f);
	const FLinearColor PanelDim(0.55f, 0.60f, 0.70f, 1.f);

	UTextBlock* MakeText(UWidgetTree* Tree, const FString& Text, const FLinearColor& Color, int32 Size,
		FName WidgetName = NAME_None)
	{
		UTextBlock* Block = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), WidgetName);
		Block->SetText(FText::FromString(Text));
		Block->SetColorAndOpacity(FSlateColor(Color));
		FSlateFontInfo Font = Block->GetFont();
		Font.Size = Size;
		Block->SetFont(Font);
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

	/** Dark plate with a gold glyph, no atlas: the project's UI look until the client atlas is imported. */
	FButtonStyle MakePanelButtonStyle()
	{
		FButtonStyle Style = FButtonStyle::GetDefault();
		Style.SetNormal(FSlateColorBrush(FLinearColor(0.10f, 0.11f, 0.14f, 0.90f)));
		Style.SetHovered(FSlateColorBrush(FLinearColor(0.22f, 0.19f, 0.14f, 0.96f)));
		Style.SetPressed(FSlateColorBrush(FLinearColor(0.34f, 0.27f, 0.14f, 1.f)));
		Style.SetDisabled(FSlateColorBrush(FLinearColor(0.07f, 0.07f, 0.09f, 0.60f)));
		Style.SetNormalForeground(FSlateColor(PanelGold));
		Style.SetHoveredForeground(FSlateColor(PanelInk));
		Style.SetPressedForeground(FSlateColor(PanelInk));
		Style.SetDisabledForeground(FSlateColor(PanelDim));
		return Style;
	}

	UButton* MakePanelButton(UWidgetTree* Tree, const FString& Caption, int32 FontSize, FName WidgetName)
	{
		// Mouse-only button (ULXJPanelButton calls the protected InitIsFocusable(false) in its constructor).
		UButton* Button = Tree->ConstructWidget<ULXJPanelButton>(ULXJPanelButton::StaticClass(), WidgetName);
		Button->SetStyle(MakePanelButtonStyle());
		FButtonStyle Style = Button->GetStyle();
		Style.NormalForeground = FSlateColor(PanelGold);
		Button->SetStyle(Style);
		if (UTextBlock* Label = MakeText(Tree, Caption, PanelGold, FontSize))
		{
			Label->SetJustification(ETextJustify::Center);
			Button->SetContent(Label);
		}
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
	static const TCHAR* RowLabelsText[RowCount] = {
		TEXT("性别"), TEXT("头发"), TEXT("脸"), TEXT("武器"), TEXT("身高"), TEXT("体格")
	};

	SelectedRow = (SelectedRow + Delta + RowCount) % RowCount;
	RefreshRows();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: row %d/%d %s -> %s"),
		SelectedRow + 1, RowCount, RowLabelsText[SelectedRow], *DescribeSelection());
}

void ULXJCreationWidget::StepChoice(int32 Delta)
{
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
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: %s"), *DescribeSelection());
	}
}

void ULXJCreationWidget::ResetSelection()
{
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
}

bool ULXJCreationWidget::TryCommit()
{
	const FLXJCharacterDef Definition = GetDefinition();
	if (!Definition.HasValidName())
	{
		if (StatusText)
		{
			StatusText->SetText(FText::FromString(TEXT("请先输入角色名字")));
		}
		if (NameBox)
		{
			NameBox->SetError(FText::FromString(TEXT("请先输入角色名字")));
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
	Flow->CommitCharacter(Definition);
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

	// The client dialog: 251x389, anchored bottom-right with offset (-15, -90) (CREATION-UI-ORIGINAL.md 2).
	// Filling the viewport with the canvas lets the dialog keep that anchor; the whole root is non-hit-testable
	// so the 3D viewport still receives the camera drag/wheel outside the controls.
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), FName(TEXT("CreationDialogSize")));
	Box->SetWidthOverride(251.f);
	Box->SetHeightOverride(389.f);
	Box->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	if (UCanvasPanelSlot* DialogSlot = Root->AddChildToCanvas(Box))
	{
		DialogSlot->SetAnchors(FAnchors(1.f, 1.f));
		DialogSlot->SetAlignment(FVector2D(1.f, 1.f));
		DialogSlot->SetPosition(FVector2D(-15.f, -90.f));
		DialogSlot->SetSize(FVector2D(251.f, 389.f));
		DialogSlot->SetAutoSize(false);
	}

	// Dark plate + 1px gold edge, made from two Borders because the atlas is not imported yet.
	UBorder* Edge = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), FName(TEXT("CreationDialogEdge")));
	Edge->SetBrushColor(PanelEdge);
	Edge->SetPadding(FMargin(1.f));
	Edge->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Box->AddChild(Edge);

	UBorder* Back = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), FName(TEXT("CreationDialogBack")));
	Back->SetBrushColor(PanelBack);
	Back->SetPadding(FMargin(0.f));
	Back->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Edge->SetContent(Back);

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), FName(TEXT("CreationDialogCanvas")));
	Canvas->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Back->SetContent(Canvas);

	// Caption: 251x19 title bar at the top of the dialog.
	if (UTextBlock* Title = MakeText(WidgetTree, TEXT("创建角色"), PanelGold, 13, FName(TEXT("TitleText"))))
	{
		Title->SetJustification(ETextJustify::Center);
		Place(Canvas, Title, 0.f, 2.f, 251.f, 18.f);
	}

	// Name row: label 21,56; edit box 60,50 120x21; overlap-check button 185,52 56x19.
	// Name uniqueness is a creation service that does not exist yet, so that button is disabled, not a fake check.
	Place(Canvas, MakeText(WidgetTree, TEXT("名字"), PanelInk, 11, FName(TEXT("NameLabel"))), 21.f, 56.f, 36.f, 16.f);
	NameBox = WidgetTree->ConstructWidget<UEditableTextBox>(UEditableTextBox::StaticClass(), FName(TEXT("NameBox")));
	NameBox->SetHintText(FText::FromString(TEXT("请输入名字")));
	NameBox->SetText(FText::FromString(Name));
	NameBox->SetForegroundColor(PanelInk);
	NameBox->SetClearKeyboardFocusOnCommit(true);
	NameBox->OnTextChanged.AddDynamic(this, &ULXJCreationWidget::OnNameChanged);
	Place(Canvas, NameBox, 60.f, 50.f, 120.f, 21.f);

	if (UButton* Overlap = MakePanelButton(WidgetTree, TEXT("重名检查"), 9, FName(TEXT("Button_OverlapCheck"))))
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
	static const TCHAR* RowLabelsText[4] = { TEXT("性别"), TEXT("头发"), TEXT("脸"), TEXT("武器") };
	static const float RowY[4] = { 110.f, 140.f, 170.f, 220.f };
	static const float ArrowY[4] = { 108.f, 138.f, 167.f, 217.f };
	for (int32 Row = 0; Row < 4; ++Row)
	{
		UTextBlock* Label = MakeText(WidgetTree, RowLabelsText[Row], PanelDim, 11,
			FName(*FString::Printf(TEXT("RowLabel%d"), Row)));
		RowLabels.Add(Label);
		Place(Canvas, Label, 21.f, RowY[Row], 60.f, 16.f);

		UTextBlock* Value = MakeText(WidgetTree, TEXT("--"), PanelInk, 12,
			FName(*FString::Printf(TEXT("Value%d"), Row)));
		Value->SetJustification(ETextJustify::Center);
		ValueBlocks.Add(Value);
		Place(Canvas, Value, 91.f, RowY[Row], 100.f, 20.f);

		UButton* Left = MakePanelButton(WidgetTree, TEXT("‹"), 10,
			FName(*FString::Printf(TEXT("Button_Row%d_Left"), Row)));
		Place(Canvas, Left, 60.f, ArrowY[Row], 25.f, 15.f);
		UButton* Right = MakePanelButton(WidgetTree, TEXT("›"), 10,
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
	static const TCHAR* GaugeLabels[2] = { TEXT("身高"), TEXT("体格") };
	static const float GaugeY[2] = { 275.f, 305.f };
	for (int32 Gauge = 0; Gauge < 2; ++Gauge)
	{
		UTextBlock* Label = MakeText(WidgetTree, GaugeLabels[Gauge], PanelDim, 11,
			FName(*FString::Printf(TEXT("RowLabel%d"), 4 + Gauge)));
		RowLabels.Add(Label);
		Place(Canvas, Label, 21.f, GaugeY[Gauge], 60.f, 16.f);

		USlider* Bar = WidgetTree->ConstructWidget<USlider>(USlider::StaticClass(),
			FName(Gauge == 0 ? TEXT("HeightSlider") : TEXT("BuildSlider")));
		Bar->SetMinValue(0.f);
		Bar->SetMaxValue(1.f);
		Bar->SetStepSize(0.05f);
		Bar->SetValue(Gauge == 0 ? Height : Build);
		Bar->SetSliderBarColor(PanelInk);
		Bar->SetSliderHandleColor(PanelGold);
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
	if (UButton* Create = MakePanelButton(WidgetTree, TEXT("创建"), 12, FName(TEXT("Button_Create"))))
	{
		Create->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnCreateClicked);
		Place(Canvas, Create, 53.f, 350.f, 56.f, 19.f);
	}
	if (UButton* Cancel = MakePanelButton(WidgetTree, TEXT("取消"), 12, FName(TEXT("Button_Cancel"))))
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
			RowLabels[Index]->SetColorAndOpacity(FSlateColor(Index == SelectedRow ? PanelGold : PanelDim));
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
static FAutoConsoleCommandWithWorld GCharMakePanelCheckCommand(
	TEXT("LingXuJie.CharMakePanelCheck"),
	TEXT("Verify the character-creation UMG panel controls and state wiring in PIE (debug check)."),
	FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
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

			USlider* HeightSlider = Cast<USlider>(Find(TEXT("HeightSlider")));
			USlider* BuildSlider = Cast<USlider>(Find(TEXT("BuildSlider")));
			UEditableTextBox* NameBox = Cast<UEditableTextBox>(Find(TEXT("NameBox")));
			Check(HeightSlider && HeightSlider->OnValueChanged.IsBound(), TEXT("height slider has no value binding"));
			Check(BuildSlider && BuildSlider->OnValueChanged.IsBound(), TEXT("build slider has no value binding"));
			Check(NameBox && NameBox->OnTextChanged.IsBound(), TEXT("name box has no text binding"));

			auto FindBaseComponent = [World]() -> USkeletalMeshComponent*
			{
				for (TActorIterator<ASkeletalMeshActor> It(World); It; ++It)
				{
					if (It->ActorHasTag(FName(TEXT("CreationPreviewBody"))))
					{
						return It->GetSkeletalMeshComponent();
					}
				}
				return nullptr;
			};
			auto StanceName = [&FindBaseComponent]() -> FString
			{
				USkeletalMeshComponent* Base = FindBaseComponent();
				if (UAnimSingleNodeInstance* Node = Base ? Base->GetSingleNodeInstance() : nullptr)
				{
					if (UAnimationAsset* Asset = Node->GetAnimationAsset())
					{
						return Asset->GetName();
					}
				}
				return FString(TEXT("none"));
			};
			auto BaseFeetZ = [&FindBaseComponent]() -> float
			{
				USkeletalMeshComponent* Base = FindBaseComponent();
				if (!Base)
				{
					return 0.f;
				}
				FVector Origin, Extent;
				Base->GetOwner()->GetActorBounds(false, Origin, Extent);
				return Origin.Z - Extent.Z;
			};

			// Defaults after reset.
			Panel->ResetSelection();
			const FLXJCharacterDef Defaults = Panel->GetDefinition();
			Check(Defaults.Name.IsEmpty() && Defaults.Sex == 0 && Defaults.Hair == 0 && Defaults.Face == 0 &&
				Defaults.Weapon == 0 && FMath::IsNearlyEqual(Defaults.Height, 0.5f) &&
				FMath::IsNearlyEqual(Defaults.Build, 0.5f), TEXT("reset did not restore the defaults"));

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
			USkeletalMeshComponent* BaseComponent = FindBaseComponent();
			Check(BaseComponent != nullptr, TEXT("preview base body component missing"));
			if (BaseComponent)
			{
				Check(StanceName().EndsWith(TEXT("stand_gum")),
					FString::Printf(TEXT("default stance is %s, expected stand_gum"), *StanceName()));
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
				Check(StanceName().EndsWith(TEXT("stand_chang")),
					FString::Printf(TEXT("weapon 3 stance is %s, expected stand_chang"), *StanceName()));

				// Cancel back to defaults, then drive both sliders: (Build, Height, Build) = (1.05, 0.95, 1.05).
				if (UButton* Cancel2 = FindButton(TEXT("Button_Cancel")))
				{
					Cancel2->OnClicked.Broadcast();
				}
				const float FeetBeforeScale = BaseFeetZ();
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
				const float FeetAfterScale = BaseFeetZ();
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
				Check(ScaledParts == 17,
					FString::Printf(TEXT("scaled part count=%d, expected 17 (base + 8 hair + 8 face)"), ScaledParts));

				if (UButton* Cancel3 = FindButton(TEXT("Button_Cancel")))
				{
					Cancel3->OnClicked.Broadcast();
				}
				Check(BaseComponent->GetRelativeScale3D().Equals(FVector(1.f), 0.001f),
					FString::Printf(TEXT("cancel did not restore scale (%s)"),
						*BaseComponent->GetRelativeScale3D().ToString()));
				Check(StanceName().EndsWith(TEXT("stand_gum")),
					FString::Printf(TEXT("cancel did not restore stance (%s)"), *StanceName()));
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
		}

		const FString Path = FPaths::ProjectSavedDir() / TEXT("scratch/charmake_panel_check.txt");
		const FString Summary = FString::Printf(TEXT("CHARMAKE_PANEL: %s failures=%d\n%s"),
			Failures == 0 ? TEXT("PASS") : TEXT("FAIL"), Failures, *Report);
		FFileHelper::SaveStringToFile(Summary, *Path);
		FString Flat = Summary;
		Flat.ReplaceInline(TEXT("\n"), TEXT(" | "));
		UE_LOG(LogTemp, Log, TEXT("[LingXuJie] %s"), *Flat);
	}));
