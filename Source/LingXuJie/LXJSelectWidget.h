// The character-select panel as a UMG widget built in C++ (LXJ-521).
//
// Layout and texts come from the fixed client's decoded Image/InterfaceScript/CharSelectDlg.bin
// (Tools/prepare_char_select_ui.py -> Assets/UI/char_select/char_select_layout.json): a 197x345
// dialog anchored top-right at (-15, +90) (LXJ-588; old bottom-right reading was wrong),
// atlas /Game/UI/CharMake/T_CharMakeAtlas, title and
// header label (选择角色), two header images, five character-slot buttons, and the create /
// delete / connect / logout buttons.
//
// LXJ-566: the flow carries a local five-slot character roster (saved with a USaveGame). Every
// occupied slot button is enabled and selects that character; the delete button asks once
// (message 12, 确定要删除该角色吗？) before deleting the selected slot. This is a local replica
// save, not the original client's account/server protocol.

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
	/** Reads the local roster from the flow subsystem and updates all slot buttons / texts. */
	void RefreshFromFlow();

	/** PIE readback for LingXuJie.SelectPanelCheck: returns failures and appends a report. */
	int32 RunPanelCheck(FString& OutReport);

	/** LXJ-782: a character was picked in the 3D scene (bone pick); same path as clicking the
	 *  standpoint's list row (reference CCharSelect::Process -> SelectPlayer(i)). */
	void SelectStandpointFromScene(int32 Standpoint) { SelectSlot(Standpoint); }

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
	UFUNCTION() void OnSlot1Clicked();
	UFUNCTION() void OnSlot2Clicked();
	UFUNCTION() void OnSlot3Clicked();
	UFUNCTION() void OnSlot4Clicked();
	UFUNCTION() void OnDeleteClicked();

	/** Shared slot-click path: clear a pending delete, select the slot, refresh the panel. */
	void SelectSlot(int32 Index);

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> SlotTexts;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UButton>> SlotButtons;

	UPROPERTY(Transient)
	TObjectPtr<UButton> CreateButton;

	UPROPERTY(Transient)
	TObjectPtr<UButton> DeleteButton;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> DeleteLabel;

	/** Slot whose delete is waiting for the second click, or INDEX_NONE. */
	int32 PendingDeleteIndex = INDEX_NONE;

	/** LXJ-525: title-bar drag state (#MOVEABLE 1). */
	bool bDialogDragging = false;
	FVector2D DialogDragStartMouse = FVector2D::ZeroVector;
	FVector2D DialogDragStartPosition = FVector2D::ZeroVector;
};
