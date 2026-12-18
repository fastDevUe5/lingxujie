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
//
// The interactive controls are official UMG widgets (UEditableTextBox / UButton / USlider); their delegates are the
// dynamic OnTextChanged / OnClicked / OnValueChanged events, and the controller uses FInputModeGameAndUI so the
// same panel state serves mouse and Enhanced Input (NEXT-SESSION 528, LXJ-488).

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "Components/Button.h"
#include "LXJCharacterDef.h"
#include "LXJCreationWidget.generated.h"

class UDataTable;
class UEditableTextBox;
class UImage;
class USlider;
class UTextBlock;

/**
 * A mouse-only UButton: InitIsFocusable(false) in the constructor is the official hook (UButton.h:206
 * "Initialize IsFocusable in the constructor before the SWidget is constructed"). Keyboard stays with
 * Enhanced Input, so clicking an arrow button must not leave arrow keys captured by Slate focus.
 */
UCLASS()
class LINGXUJIE_API ULXJPanelButton : public UButton
{
	GENERATED_BODY()

public:
	ULXJPanelButton() { InitIsFocusable(false); }
};

UCLASS()
class LINGXUJIE_API ULXJCreationWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** Binds the option table; every label the panel shows comes from its rows (CREATION-PLAN P1). */
	void SetOptionTable(UDataTable* InTable);

	/** Which option each row currently shows; kept here so the widget can be driven from code or a test. */
	void SetSelection(uint8 InSex, uint8 InHair, uint8 InFace, uint8 InWeapon);

	/** Row cursor: 0..3 are table options, 4..5 are the height/build sliders (P2/P3). */
	int32 GetSelectedRow() const { return SelectedRow; }
	int32 GetRowCount() const { return RowCount; }

	/** Number of options in a table group; 0 for the slider rows or when no table is bound. */
	int32 GetOptionCount(int32 GroupIndex) const;

	/** Cursor movement, driven by the controller's Enhanced Input bindings (P2). */
	void StepRow(int32 Delta);
	void StepChoice(int32 Delta);
	void ResetSelection();

	/** Programmatic name entry (tests / reset); the live text box calls OnNameChanged the same way. */
	void SetName(const FString& InName);
	FString GetName() const;
	void SetHeight(float InHeight);
	void SetBuild(float InBuild);

	/** The definition Enter commits; the flow subsystem carries it to the next scene. */
	FLXJCharacterDef GetDefinition() const;

	/** One line for the input logs: the selected row's current value. */
	FString DescribeSelection() const;

	/** LXJ-514: the left-side helper (香香) state for the machine checks. */
	int32 GetHelperSpeechPage() const { return HelperSpeechPage; }
	UImage* GetHelperSpriteWidget() const { return HelperSprite; }
	UWidget* GetHelperSpeechWidget() const { return HelperSpeech; }

	/** Rebuilds every label, the row highlight and the slider/name-box values from the current state. */
	void RefreshRows();

	/**
	 * Validate and commit the current definition. Returns false without travelling when the name is empty or
	 * whitespace-only; the create button and the controller's Confirm both go through this one entry.
	 */
	bool TryCommit();

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	void BuildTree();
	FText OptionLabel(int32 GroupIndex, uint8 Index) const;
	FName OptionRowName(int32 GroupIndex, int32 Index) const;

	/** Push the current definition into the preview GameMode (history: one hair/face actor per option). */
	void ApplyToPreview();

	/** Slider/button/name callbacks (dynamic UMG delegates need UFUNCTIONs). */
	UFUNCTION() void OnSexLeft();
	UFUNCTION() void OnSexRight();
	UFUNCTION() void OnHairLeft();
	UFUNCTION() void OnHairRight();
	UFUNCTION() void OnFaceLeft();
	UFUNCTION() void OnFaceRight();
	UFUNCTION() void OnWeaponLeft();
	UFUNCTION() void OnWeaponRight();
	UFUNCTION() void OnHeightChanged(float Value);
	UFUNCTION() void OnBuildChanged(float Value);
	UFUNCTION() void OnNameChanged(const FText& Text);
	UFUNCTION() void OnCreateClicked();
	UFUNCTION() void OnCancelClicked();

	/** sex/hair/face/weapon + height + build, in the client's row order. */
	static constexpr int32 RowCount = 6;

	/** LXJ-514: helper (香香) widgets and behaviour, from the fixed client's Helper.bin / 34.bin. */
	void SetHelperSpriteFrame(int32 Frame);
	void ShowHelperSpeech(uint8 ForWeapon);
	void HideHelperSpeech();

	/** Slider/button/name callbacks (dynamic UMG delegates need UFUNCTIONs). */
	UFUNCTION() void OnHelperSpeechClose();

	/** Set only while RefreshRows pushes state into the sliders, so their OnValueChanged is ignored. */
	bool bSyncingControls = false;

	/** LXJ-525: title-bar drag state (#MOVEABLE 1). */
	bool bDialogDragging = false;
	FVector2D DialogDragStartMouse = FVector2D::ZeroVector;
	FVector2D DialogDragStartPosition = FVector2D::ZeroVector;

	int32 SelectedRow = 0;
	uint8 Sex = 0;
	uint8 Hair = 0;
	uint8 Face = 0;
	uint8 Weapon = 0;
	float Height = 0.5f;
	float Build = 0.5f;
	FString Name;

	/** Set by the scene; the widget never hard-codes an option label. */
	UPROPERTY(Transient)
	TObjectPtr<UDataTable> OptionTable;

	UPROPERTY(Transient)
	TObjectPtr<UEditableTextBox> NameBox;

	UPROPERTY(Transient)
	TObjectPtr<USlider> HeightSlider;

	UPROPERTY(Transient)
	TObjectPtr<USlider> BuildSlider;

	/** The six row labels (four options + height + build) for the keyboard-selection highlight. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> RowLabels;

	/** The four option value texts (sex/hair/face/weapon). */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> ValueBlocks;

	/** Error/feedback line under the name field; not part of the client layout, needed to explain a blocked create. */
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> StatusText;

	/** LXJ-514: left-side helper sprite (helper.tif, six 60x80 frames, 100 ms each). */
	UPROPERTY(Transient)
	TObjectPtr<UImage> HelperSprite;

	/** LXJ-514: the speech balloon ($HELPERSPEECHDLG 34.bin); collapsed while HelperSpeechPage == 0. */
	UPROPERTY(Transient)
	TObjectPtr<UWidget> HelperSpeech;

	/** LXJ-514: balloon text. Helper_Msg.bin is blocked (unknown key), so this stays empty for now. */
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> HelperSpeechText;

	UPROPERTY(Transient)
	TObjectPtr<UButton> HelperSpeechClose;

	/** LXJ-514: the speech page currently open (0 = the client's IsListEmpty() = closed). */
	int32 HelperSpeechPage = 0;
	/** LXJ-514: sprite animation clock (seconds) and current frame. */
	float HelperAnimTime = 0.f;
	int32 HelperFrame = 0;
};
