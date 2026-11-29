#include "LXJCreationWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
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

	const int32 RowCount = OptionTable ? OptionTable->GetRowMap().Num() : 0;
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: panel bound to %s (%d row(s) from the DataTable)"),
		OptionTable ? *OptionTable->GetName() : TEXT("no table"), RowCount);
}

void ULXJCreationWidget::SetSelection(uint8 InSex, uint8 InHair, uint8 InFace, uint8 InWeapon)
{
	Sex = InSex;
	Hair = InHair;
	Face = InFace;
	Weapon = InWeapon;
	RefreshRows();
}

FText ULXJCreationWidget::OptionLabel(int32 GroupIndex, uint8 Index) const
{
	// Row names are <group>_<two-digit index>, e.g. hair_03; the table is the only source of the text.
	static const TCHAR* GroupKeys[] = { TEXT("sex"), TEXT("hair"), TEXT("face"), TEXT("weapon") };
	if (!OptionTable || GroupIndex < 0 || GroupIndex >= static_cast<int32>(UE_ARRAY_COUNT(GroupKeys)))
	{
		return FText::FromString(TEXT("--"));
	}

	const FName RowName(*FString::Printf(TEXT("%s_%02d"), GroupKeys[GroupIndex], Index));
	if (const FCharMakeOptionRow* Row = OptionTable->FindRow<FCharMakeOptionRow>(RowName, TEXT("ULXJCreationWidget"), false))
	{
		return FText::FromString(Row->Label);
	}
	return FText::FromString(TEXT("--"));
}

TSharedRef<SWidget> ULXJCreationWidget::RebuildWidget()
{
	BuildTree();
	return Super::RebuildWidget();
}

void ULXJCreationWidget::NativeConstruct()
{
	Super::NativeConstruct();
	RefreshRows();
}

void ULXJCreationWidget::BuildTree()
{
	if (!WidgetTree || RowsBox)
	{
		return;
	}

	USizeBox* Root = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Root->SetWidthOverride(520.f);

	UBorder* Back = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Back->SetBrushColor(PanelBack);
	Back->SetPadding(FMargin(18.f));
	Root->AddChild(Back);

	RowsBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Back->SetContent(RowsBox);

	// Title.
	if (UVerticalBoxSlot* Entry = RowsBox->AddChildToVerticalBox(MakeText(WidgetTree, TEXT("创建角色"), PanelGold, 26)))
	{
		Entry->SetPadding(FMargin(0.f, 0.f, 0.f, 14.f));
		Entry->SetHorizontalAlignment(HAlign_Center);
	}

	// One row per option group, in the client's order: sex, hair, face, weapon.
	static const TCHAR* Labels[] = { TEXT("性别"), TEXT("发型"), TEXT("脸型"), TEXT("武器") };
	for (int32 Index = 0; Index < 4; ++Index)
	{
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		if (UVerticalBoxSlot* RowSlot = RowsBox->AddChildToVerticalBox(Row))
		{
			RowSlot->SetPadding(FMargin(0.f, 4.f));
		}

		if (UHorizontalBoxSlot* LabelSlot = Row->AddChildToHorizontalBox(MakeText(WidgetTree, Labels[Index], PanelDim, 15)))
		{
			LabelSlot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
			LabelSlot->SetPadding(FMargin(0.f, 0.f, 12.f, 0.f));
		}

		UTextBlock* Value = MakeText(WidgetTree, TEXT("--"), PanelInk, 16);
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
			RowSlot->SetPadding(FMargin(0.f, 4.f));
		}
		Row->AddChildToHorizontalBox(MakeText(WidgetTree, Label, PanelDim, 15));
		UTextBlock* Value = MakeText(WidgetTree, TEXT("中"), PanelInk, 16);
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
	ValueBlocks[4]->SetText(FText::FromString(TEXT("中")));
	ValueBlocks[5]->SetText(FText::FromString(TEXT("中")));

	// The acceptance line for P1: the text above came from the DataTable, not from a hard-coded array.
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] CHARMAKE: labels from table 性别=%s 发型=%s 脸型=%s 武器=%s"),
		*OptionLabel(0, Sex).ToString(), *OptionLabel(1, Hair).ToString(),
		*OptionLabel(2, Face).ToString(), *OptionLabel(3, Weapon).ToString());
}
