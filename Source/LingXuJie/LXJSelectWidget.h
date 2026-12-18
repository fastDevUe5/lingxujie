// The character-select panel as a UMG widget built in C++ (LXJ-521).
//
// Layout and texts come from the fixed client's decoded Image/InterfaceScript/CharSelectDlg.bin
// (Tools/prepare_char_select_ui.py -> Assets/UI/char_select/char_select_layout.json): a 197x345
// dialog anchored bottom-right at (-15, -90), atlas /Game/UI/CharMake/T_CharMakeAtlas, title and
// header label (选择角色), two header images, five character-slot buttons, and the create /
// delete / connect / logout buttons.
//
// The flow stays the existing ULXJFlowSubsystem: create -> StartCharMake, connect -> EnterWorld
// (only with a committed definition), logout -> BeginLogin. Delete needs a persistence service we
// do not have, so it is disabled (no fake success), and only slot 0 (the committed character) is
// populated; slots 1-4 are disabled.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "LXJSelectWidget.generated.h"

class UButton;
class UImage;
class UTextBlock;

UCLASS()
class LINGXUJIE_API ULXJSelectWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** Reads the committed definition from the flow subsystem and updates the slot text. */
	void RefreshFromFlow();

	/** PIE readback for LingXuJie.SelectPanelCheck: returns failures and appends a report. */
	int32 RunPanelCheck(FString& OutReport);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	void BuildTree();

	UFUNCTION() void OnCreateClicked();
	UFUNCTION() void OnConnectClicked();
	UFUNCTION() void OnLogoutClicked();
	UFUNCTION() void OnSlot0Clicked();

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Slot0Text;

	UPROPERTY(Transient)
	TObjectPtr<UButton> Slot0Button;

	/** LXJ-525: title-bar drag state (#MOVEABLE 1). */
	bool bDialogDragging = false;
	FVector2D DialogDragStartMouse = FVector2D::ZeroVector;
	FVector2D DialogDragStartPosition = FVector2D::ZeroVector;
};
