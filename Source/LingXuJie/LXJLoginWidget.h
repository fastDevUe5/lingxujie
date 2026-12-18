// The login panel as a UMG widget built in C++ (LXJ-523).
//
// Layout and texts come from the fixed client's decoded Image/InterfaceScript/IDDlg.bin
// (Tools/prepare_login_ui.py -> Assets/UI/char_login/char_login_layout.json): a 197x150 dialog
// centered at (0, -30), atlas /Game/UI/CharMake/T_CharMakeAtlas, title 连接, labels 账号 / 密码,
// two edit boxes (the password one is #SECRET 1) and the buttons 登录 / 取消.
//
// There is no account service or exit flow in the project, so the login button keeps the only
// working front-end route (StartCharMake, same as the old HUD's create-character entry) and 取消 is
// disabled rather than closing the editor/game; the credentials are not validated or sent.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "LXJLoginWidget.generated.h"

class UButton;
class UEditableTextBox;
class UTextBlock;

UCLASS()
class LINGXUJIE_API ULXJLoginWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** PIE readback for LingXuJie.LoginPanelCheck: returns failures and appends a report. */
	int32 RunPanelCheck(FString& OutReport);

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	void BuildTree();

	UFUNCTION() void OnLoginClicked();
	UFUNCTION() void OnCancelClicked();

	UPROPERTY(Transient)
	TObjectPtr<UEditableTextBox> IdBox;

	UPROPERTY(Transient)
	TObjectPtr<UEditableTextBox> PasswordBox;

	UPROPERTY(Transient)
	TObjectPtr<UButton> LoginButton;

	/** LXJ-525: title-bar drag state (#MOVEABLE 1). */
	bool bDialogDragging = false;
	FVector2D DialogDragStartMouse = FVector2D::ZeroVector;
	FVector2D DialogDragStartPosition = FVector2D::ZeroVector;
};
