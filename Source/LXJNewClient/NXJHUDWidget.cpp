#include "NXJHUDWidget.h"
#include "NXJCharacter.h"
#include "NXJTarget.h"
#include "NXJHealthComponent.h"
#include "NXJGameSubsystem.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Border.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Components/TextBlock.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"

TSharedRef<SWidget> UNXJHUDWidget::RebuildWidget()
{
	BuildTree();
	return Super::RebuildWidget();
}

void UNXJHUDWidget::BuildTree()
{
	if (!WidgetTree || WidgetTree->RootWidget)
	{
		return;
	}

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Root"));
	Root->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	WidgetTree->RootWidget = Root;

	UBorder* Panel = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Panel"));
	Panel->SetBrushColor(FLinearColor(0.012f, 0.022f, 0.030f, 0.86f));
	Panel->SetPadding(FMargin(22.0f, 14.0f));
	Panel->SetVisibility(ESlateVisibility::SelfHitTestInvisible);

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("Column"));
	Column->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Panel->SetContent(Column);

	const FLinearColor Gold(0.95f, 0.78f, 0.45f, 1.0f);
	const FLinearColor Moon(0.90f, 0.91f, 0.84f, 1.0f);
	const FLinearColor Cyan(0.58f, 0.86f, 0.82f, 1.0f);

	AddLine(Column, TEXT("NEW CLIENT  /  SPIRIT COURTYARD"), 22, Gold);
	HealthText = AddLine(Column, TEXT("HP 100 / 100"), 20, Moon);
	TargetText = AddLine(Column, TEXT("Target: --"), 20, Cyan);
	CountText = AddLine(Column, TEXT("Defeats 0   Deaths 0"), 20, Moon);
	StatusText = AddLine(Column, TEXT("Status: NEW GAME"), 17, Gold);
	HelpText = AddLine(Column, TEXT("WASD Move  |  LMB / Space Attack  |  F5 Save  |  F9 Load  |  R Reset"), 15, Moon);

	if (UCanvasPanelSlot* PanelSlot = Root->AddChildToCanvas(Panel))
	{
		PanelSlot->SetAnchors(FAnchors(0.0f, 0.0f));
		PanelSlot->SetAlignment(FVector2D(0.0f, 0.0f));
		PanelSlot->SetPosition(FVector2D(24.0f, 24.0f));
		PanelSlot->SetAutoSize(true);
	}
}

UTextBlock* UNXJHUDWidget::AddLine(UVerticalBox* Column, const FString& Text, int32 FontSize, const FLinearColor& Color)
{
	UTextBlock* Block = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
	Block->SetText(FText::FromString(Text));
	Block->SetColorAndOpacity(FSlateColor(Color));
	Block->SetShadowOffset(FVector2D(1.0f, 1.0f));
	Block->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.8f));
	Block->SetVisibility(ESlateVisibility::SelfHitTestInvisible);

	FSlateFontInfo Font = Block->GetFont();
	Font.Size = FontSize;
	Block->SetFont(Font);

	if (UVerticalBoxSlot* LineSlot = Column->AddChildToVerticalBox(Block))
	{
		LineSlot->SetPadding(FMargin(0.0f, 2.0f));
	}
	return Block;
}

void UNXJHUDWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);

	ANXJCharacter* Player = Cast<ANXJCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (Player && Player->GetHealth())
	{
		const UNXJHealthComponent* Hp = Player->GetHealth();
		if (HealthText)
		{
			HealthText->SetText(FText::FromString(FString::Printf(TEXT("HP %.0f / %.0f"), Hp->GetCurrentHealth(), Hp->GetMaxHealth())));
		}
	}

	ANXJTarget* Target = nullptr;
	if (UWorld* World = GetWorld())
	{
		for (TActorIterator<ANXJTarget> It(World); It; ++It)
		{
			Target = *It;
			break;
		}
	}
	if (TargetText)
	{
		if (Target && Target->GetHealth())
		{
			if (Target->IsAlive())
			{
				TargetText->SetText(FText::FromString(FString::Printf(TEXT("Target HP %.0f / %.0f"), Target->GetHealth()->GetCurrentHealth(), Target->GetHealth()->GetMaxHealth())));
			}
			else
			{
				TargetText->SetText(FText::FromString(TEXT("Target: respawning...")));
			}
		}
		else
		{
			TargetText->SetText(FText::FromString(TEXT("Target: none")));
		}
	}

	if (UNXJGameSubsystem* Subsystem = UNXJGameSubsystem::Get(this))
	{
		if (CountText)
		{
			CountText->SetText(FText::FromString(FString::Printf(TEXT("Defeats %d   Deaths %d"), Subsystem->GetDefeatCount(), Subsystem->GetPlayerDeathCount())));
		}
		if (StatusText)
		{
			StatusText->SetText(FText::FromString(FString::Printf(TEXT("Status: %s   (slot %s)"), *Subsystem->GetLastStatus(), *Subsystem->GetSaveSlotName())));
		}
	}
}
