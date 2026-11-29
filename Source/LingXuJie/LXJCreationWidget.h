// The creation panel as a UMG widget built in C++, so it can live in the scene (UWidgetComponent).
//
// Why a widget and not more Canvas drawing: the owner asked for a panel that is visible and placeable in the editor
// viewport, and a screen-space HUD can never be that. The engine's supported answer is UMG; putting a UMG widget
// into the world is UWidgetComponent (UMG/Public/Components/WidgetComponent.h:214 SetWidget, :344 SetWidgetSpace).
//
// The tree is constructed in C++ rather than in a Widget Blueprint because this project keeps gameplay and UI logic
// in C++ (AGENTS "玩法逻辑不进蓝图"): UUserWidget::RebuildWidget is the officially sanctioned place to build it,
// so there is no WBP asset to keep in sync.
//
// Rows come from the creation DataTable (FCharMakeOptionRow, P1) - nothing is hand-typed here.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "LXJCreationWidget.generated.h"

class UDataTable;
class UTextBlock;
class UVerticalBox;

UCLASS()
class LINGXUJIE_API ULXJCreationWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** Binds the option table; every label the panel shows comes from its rows (CREATION-PLAN P1). */
	void SetOptionTable(UDataTable* InTable);

	/** Which option each row currently shows; kept here so the widget can be driven from code or a test. */
	void SetSelection(uint8 InSex, uint8 InHair, uint8 InFace, uint8 InWeapon);

	/** Rebuilds the labels from the current selection. */
	void RefreshRows();

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;

private:
	void BuildTree();
	FText OptionLabel(int32 GroupIndex, uint8 Index) const;

	UPROPERTY(Transient)
	TObjectPtr<UVerticalBox> RowsBox;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> ValueBlocks;

	/** Set by the scene; the widget never hard-codes an option label. */
	UPROPERTY(Transient)
	TObjectPtr<UDataTable> OptionTable;

	uint8 Sex = 0;
	uint8 Hair = 0;
	uint8 Face = 0;
	uint8 Weapon = 0;
};
