#include "LXJCreationWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/DataTable.h"
#include "LXJCharMakeTable.h"

namespace
{
	const FLinearColor PanelBack(0.03f, 0.04f, 0.06f, 0.86f);
	const FLinearColor PanelGold(0.96f, 0.82f, 0.46f, 1.f);
	const FLinearColor PanelInk(0.90f, 0.92f, 0.96f, 1.f);
	const FLinearColor PanelDim(0.55f, 0.60f, 0.70f, 1.f);

	UTextBlock* MakeText(UWidgetTree* Tree, const FString& Text, const FLinearColor& Color, int32 Size)
	{
		UTextBlock* Block = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		Block->SetText(FText::FromString(Text));
		Block->SetColorAndOpacity(FSlateColor(Color));
		FSlateFontInfo Font = Block->GetFont();
		Font.Size = Size;
		Block->SetFont(Font);
		return Block;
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

void ULXJCreationWidget::StepRow(int32 Delta)
{
	static const TCHAR* RowLabels[RowCount] = {
		TEXT("性别"), TEXT("发型"), TEXT("脸型"), TEXT("武器"), TEXT("身高"), TEXT("体型")
	};

	SelectedRow = (SelectedRow + Delta + RowCount) % RowCount;
	RefreshRows();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: row %d/%d %s -> %s"),
		SelectedRow + 1, RowCount, RowLabels[SelectedRow], *DescribeSelection());
}

void ULXJCreationWidget::StepChoice(int32 Delta)
{
	if (SelectedRow >= 0 && SelectedRow < 4)
	{
		const int32 Count = GetOptionCount(SelectedRow);
		if (Count > 0)
		{
			if (SelectedRow == 0)
			{
				FLXJCharacterDef State;
				State.Sex = Sex;
				State.SetSex(static_cast<uint8>((Sex + Delta + Count) % Count));
				Sex = State.Sex;
				Hair = State.Hair;
				Face = State.Face;
			}
			else
			{
				uint8* Choices[] = { &Sex, &Hair, &Face, &Weapon };
				*Choices[SelectedRow] = static_cast<uint8>(
					(*Choices[SelectedRow] + Delta + Count) % Count);
			}
		}
	}
	else if (SelectedRow == 4)
	{
		Height = FMath::Clamp(Height + Delta * 0.05f, 0.f, 1.f);
	}
	else if (SelectedRow == 5)
	{
		Build = FMath::Clamp(Build + Delta * 0.05f, 0.f, 1.f);
	}

	RefreshRows();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: %s"), *DescribeSelection());
}

void ULXJCreationWidget::ResetSelection()
{
	SelectedRow = 0;
	Sex = Hair = Face = Weapon = 0;
	Height = Build = 0.5f;
	RefreshRows();
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] INPUT: cancel -> %s"), *GetDefinition().ToLogString());
}

FLXJCharacterDef ULXJCreationWidget::GetDefinition() const
{
	FLXJCharacterDef Definition;
	Definition.SetName(TEXT("少侠"));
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
	if (!WidgetTree || RowsBox)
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

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Root;

	// The widget fills the viewport; this canvas slot pins the 251x389 dialog to the right edge, vertically
	// centred. Doing the anchoring inside the canvas avoids fighting the game viewport slot (whose position
	// and desired-size setters each reset the anchors).
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Box->SetWidthOverride(251.f);
	Box->SetHeightOverride(389.f);
	if (UCanvasPanelSlot* PanelSlot = Root->AddChildToCanvas(Box))
	{
		PanelSlot->SetAnchors(FAnchors(1.f, 0.5f));
		PanelSlot->SetAlignment(FVector2D(1.f, 0.5f));
		PanelSlot->SetPosition(FVector2D(-40.f, 0.f));
		PanelSlot->SetSize(FVector2D(251.f, 389.f));
	}

	UBorder* Back = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Back->SetBrushColor(PanelBack);
	Back->SetPadding(FMargin(14.f));
	Box->AddChild(Back);

	RowsBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Back->SetContent(RowsBox);

	// Title.
	if (UVerticalBoxSlot* Entry = RowsBox->AddChildToVerticalBox(MakeText(WidgetTree, TEXT("创建角色"), PanelGold, 22)))
	{
		Entry->SetPadding(FMargin(0.f, 0.f, 0.f, 12.f));
		Entry->SetHorizontalAlignment(HAlign_Center);
	}

	// One row per option group, in the client's order: sex, hair, face, weapon.
	static const TCHAR* Labels[] = { TEXT("性别"), TEXT("发型"), TEXT("脸型"), TEXT("武器") };
	for (int32 Index = 0; Index < 4; ++Index)
	{
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		if (UVerticalBoxSlot* RowSlot = RowsBox->AddChildToVerticalBox(Row))
		{
			RowSlot->SetPadding(FMargin(0.f, 9.f));
		}

		if (UHorizontalBoxSlot* LabelSlot = Row->AddChildToHorizontalBox(MakeText(WidgetTree, Labels[Index], PanelDim, 13)))
		{
			LabelSlot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
			LabelSlot->SetPadding(FMargin(0.f, 0.f, 8.f, 0.f));
		}

		UTextBlock* Value = MakeText(WidgetTree, TEXT("--"), PanelInk, 14);
		if (UHorizontalBoxSlot* ValueSlot = Row->AddChildToHorizontalBox(Value))
		{
			ValueSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
			ValueSlot->SetHorizontalAlignment(HAlign_Center);
		}
		ValueBlocks.Add(Value);
	}

	// Height and build, shown as plain values until the sliders are wired.
	for (const TCHAR* Label : { TEXT("身高"), TEXT("体型") })
	{
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		if (UVerticalBoxSlot* RowSlot = RowsBox->AddChildToVerticalBox(Row))
		{
			RowSlot->SetPadding(FMargin(0.f, 9.f));
		}
		Row->AddChildToHorizontalBox(MakeText(WidgetTree, Label, PanelDim, 13));
		UTextBlock* Value = MakeText(WidgetTree, TEXT("中"), PanelInk, 14);
		if (UHorizontalBoxSlot* ValueSlot = Row->AddChildToHorizontalBox(Value))
		{
			ValueSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
			ValueSlot->SetHorizontalAlignment(HAlign_Center);
		}
		ValueBlocks.Add(Value);
	}

	// Bottom buttons: text only for now (input is driven by ALXJCharMakeController from P2); they exist so
	// the layout matches the client's dialog and the widget reads as a panel rather than a label list.
	UHorizontalBox* Buttons = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
	if (UVerticalBoxSlot* ButtonSlot = RowsBox->AddChildToVerticalBox(Buttons))
	{
		ButtonSlot->SetPadding(FMargin(0.f, 18.f, 0.f, 0.f));
		ButtonSlot->SetHorizontalAlignment(HAlign_Center);
	}
	for (const TCHAR* Label : { TEXT("创建"), TEXT("取消") })
	{
		if (UHorizontalBoxSlot* Entry = Buttons->AddChildToHorizontalBox(MakeText(WidgetTree, Label, PanelGold, 16)))
		{
			Entry->SetPadding(FMargin(12.f, 0.f));
		}
	}

	WidgetTree->RootWidget = Root;

	// Build the rows first, then hand the tree to Slate.
	RefreshRows();
}

void ULXJCreationWidget::RefreshRows()
{
	if (ValueBlocks.Num() < 6)
	{
		return;
	}
	ValueBlocks[0]->SetText(OptionLabel(0, Sex));
	ValueBlocks[1]->SetText(OptionLabel(1, Hair));
	ValueBlocks[2]->SetText(OptionLabel(2, Face));
	ValueBlocks[3]->SetText(OptionLabel(3, Weapon));
	ValueBlocks[4]->SetText(FText::FromString(FString::Printf(TEXT("%.0f%%"), Height * 100.f)));
	ValueBlocks[5]->SetText(FText::FromString(FString::Printf(TEXT("%.0f%%"), Build * 100.f)));

	// The acceptance line for P1: the text above came from the DataTable, not from a hard-coded array.
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: labels from table 性别=%s 发型=%s 脸型=%s 武器=%s"),
		*OptionLabel(0, Sex).ToString(), *OptionLabel(1, Hair).ToString(),
		*OptionLabel(2, Face).ToString(), *OptionLabel(3, Weapon).ToString());
}
