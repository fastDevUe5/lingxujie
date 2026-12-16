#include "LXJSelectWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "LXJCharacterDef.h"
#include "LXJFlowSubsystem.h"
#include "Styling/SlateTypes.h"

namespace
{
	const FLinearColor SelectPanelBack(0.03f, 0.04f, 0.06f, 0.86f);
	const FLinearColor SelectPanelEdge(0.72f, 0.60f, 0.34f, 0.90f);
	const FLinearColor SelectPanelGold(0.96f, 0.82f, 0.46f, 1.f);
	const FLinearColor SelectPanelInk(0.90f, 0.92f, 0.96f, 1.f);
	const FLinearColor SelectPanelDim(0.55f, 0.60f, 0.70f, 1.f);

	UTextBlock* MakeSelectText(UWidgetTree* Tree, const FString& Text, const FLinearColor& Color, int32 Size,
		FName WidgetName)
	{
		UTextBlock* Block = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), WidgetName);
		Block->SetText(FText::FromString(Text));
		Block->SetColorAndOpacity(FSlateColor(Color));
		FSlateFontInfo Font = Block->GetFont();
		Font.Size = Size;
		Block->SetFont(Font);
		Block->SetJustification(ETextJustify::Center);
		// The front-end keys are polled by the GameMode; the prompt must not take mouse/keyboard focus.
		Block->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		return Block;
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

	// Centered 560x178 dark plate with the same 1px gold edge as the creation panel. No atlas yet.
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), FName(TEXT("SelectPromptSize")));
	Box->SetWidthOverride(560.f);
	Box->SetHeightOverride(178.f);
	Box->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	if (UCanvasPanelSlot* BoxSlot = Root->AddChildToCanvas(Box))
	{
		BoxSlot->SetAnchors(FAnchors(0.5f, 0.5f));
		BoxSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		BoxSlot->SetPosition(FVector2D(0.f, 0.f));
		BoxSlot->SetSize(FVector2D(560.f, 178.f));
		BoxSlot->SetAutoSize(false);
	}

	UBorder* Edge = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), FName(TEXT("SelectPromptEdge")));
	Edge->SetBrushColor(SelectPanelEdge);
	Edge->SetPadding(FMargin(1.f));
	Edge->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Box->AddChild(Edge);

	UBorder* BackBorder = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), FName(TEXT("SelectPromptBack")));
	BackBorder->SetBrushColor(SelectPanelBack);
	BackBorder->SetPadding(FMargin(0.f));
	BackBorder->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Edge->SetContent(BackBorder);

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), FName(TEXT("SelectPromptCanvas")));
	Canvas->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	BackBorder->SetContent(Canvas);

	auto Place = [Canvas](UWidget* Child, float X, float Y, float Width, float Height)
	{
		if (Child && Canvas)
		{
			if (UCanvasPanelSlot* ChildSlot = Canvas->AddChildToCanvas(Child))
			{
				ChildSlot->SetAnchors(FAnchors(0.f, 0.f));
				ChildSlot->SetAlignment(FVector2D(0.f, 0.f));
				ChildSlot->SetPosition(FVector2D(X, Y));
				ChildSlot->SetSize(FVector2D(Width, Height));
				ChildSlot->SetAutoSize(false);
			}
		}
	};

	Place(MakeSelectText(WidgetTree, TEXT("角色选择"), SelectPanelGold, 22, FName(TEXT("SelectTitle"))),
		0.f, 18.f, 558.f, 34.f);
	NameText = MakeSelectText(WidgetTree, TEXT("角色："), SelectPanelInk, 16, FName(TEXT("SelectName")));
	Place(NameText, 0.f, 62.f, 558.f, 30.f);
	HintText = MakeSelectText(WidgetTree, TEXT("按 Enter 进入世界　按 Esc 返回登录"), SelectPanelDim, 13,
		FName(TEXT("SelectHint")));
	Place(HintText, 0.f, 116.f, 558.f, 26.f);
}

void ULXJSelectWidget::RefreshFromFlow()
{
	ULXJFlowSubsystem* Flow = ULXJFlowSubsystem::Get(GetOwningPlayer());
	const bool bHasDefinition = Flow && Flow->HasCharacterDef();
	const FString Name = bHasDefinition ? Flow->GetCharacterDef().Name : FString(TEXT("-"));
	if (NameText)
	{
		NameText->SetText(FText::FromString(bHasDefinition
			? FString::Printf(TEXT("角色：%s"), *Name)
			: FString(TEXT("未找到已创建角色"))));
	}
	if (HintText)
	{
		HintText->SetText(FText::FromString(bHasDefinition
			? FString(TEXT("按 Enter 进入世界　按 Esc 返回登录"))
			: FString(TEXT("按 Esc 返回登录"))));
	}
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] SELECT_PROMPT: has_def=%d name=%s"), bHasDefinition ? 1 : 0, *Name);
}
