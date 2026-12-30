// The login panel as a UMG widget built in C++ (LXJ-523; LXJ-555 = IDDlg_N3 skin).
//
// LXJ-555: the live official 2026 client (owner-authorized reference) ships IDDlg_N3.bin:
// 196x150 dialog centered at (0, -30), labels 账号/密码 at y 32/60, edit boxes at y 31/59, the
// same 登录/取消 buttons, two buttons above the dialog (游戏官网/账号注册 at (25,-30)/(102,-30),
// 70x21, atlas rects (700,692)-(770,713)/(700,734)-(770,755)), a 保存账号 check box at (24,86,16,16)
// (checked cell (751,18)-(769,36) / unchecked (751,0)-(769,18) of page 201 = 2D/6.tif) and the
// texts 1198/1199 (CN2025 image_msg) + 1698 (live 2026 image_msg only).
// The layout data is written by Tools/prepare_login_ui_n3.py -> Assets/UI/login_ui/login_ui_layout.json.
// Owner screenshots 01/02 also show the two login bars (LXJ-506 textures) and the 16+ CADPA badge.
//
// The earlier fixed-CN2025 IDDlg.bin layout (197x150, labels y42/74) stays in
// Assets/UI/char_login/char_login_layout.json as history.
//
// LXJ-556 + LXJ-725: the first login screen is the server list.  Since LXJ-725 the layer follows
// the fixed CN2025 ServerListDlg.bin script (Assets/UI/login_ui/server_list_layout.json): window
// POINT 251x389, centre offset (0,-50), title 15,3, LISTCTRL 30,30 200x350 head 23 / body 25 /
// columns 65+120, buttons 连接 40,350 75x19 / 退出 140,350 75x19 (text ids 471/472/473/475).
// The four sample rows (剑啸苍穹(新服)/群雄逐鹿/金戈铁马/卧虎藏龙) are runtime data, not a
// server-list service.  It is shown first; the connection dialog is Collapsed until 连接 is clicked.
//
// There is no account service or exit flow in the project, so the login button keeps the only
// working front-end route (StartCharMake, same as the old HUD's create-character entry) and 取消 is
// disabled rather than closing the editor/game; the credentials are not validated or sent.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "LXJLoginWidget.generated.h"

class UButton;
class UCheckBox;
class UEditableTextBox;
class UTextBlock;

UCLASS()
class LINGXUJIE_API ULXJLoginWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** PIE readback for LingXuJie.LoginPanelCheck: returns failures and appends a report. */
	int32 RunPanelCheck(FString& OutReport);

	// LXJ-562: the second-password keypad is now real UMG UButton.OnClicked buttons (formerly UImage
	// hit regions dispatched from NativeOnMouseButtonDown).  One no-arg UFUNCTION per button because
	// FOnButtonClickedEvent is a dynamic multicast delegate with no parameters.
	UFUNCTION() void OnSecondPasswordDigit0Clicked();
	UFUNCTION() void OnSecondPasswordDigit1Clicked();
	UFUNCTION() void OnSecondPasswordDigit2Clicked();
	UFUNCTION() void OnSecondPasswordDigit3Clicked();
	UFUNCTION() void OnSecondPasswordDigit4Clicked();
	UFUNCTION() void OnSecondPasswordDigit5Clicked();
	UFUNCTION() void OnSecondPasswordDigit6Clicked();
	UFUNCTION() void OnSecondPasswordDigit7Clicked();
	UFUNCTION() void OnSecondPasswordDigit8Clicked();
	UFUNCTION() void OnSecondPasswordDigit9Clicked();
	UFUNCTION() void OnSecondPasswordDeleteClicked();
	UFUNCTION() void OnSecondPasswordConfirmClicked();
	UFUNCTION() void OnSecondPasswordCloseClicked();

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseMove(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	void BuildTree();
	void BuildServerList(class UCanvasPanel* Root);
	void SelectServer(int32 Index);

	UFUNCTION() void OnLoginClicked();
	UFUNCTION() void OnCancelClicked();
	// LXJ-555: IDDlg_N3 controls (owner-authorized 2026 official reference).
	UFUNCTION() void OnSiteClicked();
	UFUNCTION() void OnRegisterClicked();
	UFUNCTION() void OnSaveAccountChanged(bool bIsChecked);
	// LXJ-556 + LXJ-725: server list layer (fixed CN2025 ServerListDlg.bin).
	UFUNCTION() void OnServerRow0Clicked();
	UFUNCTION() void OnServerRow1Clicked();
	UFUNCTION() void OnServerRow2Clicked();
	UFUNCTION() void OnServerRow3Clicked();
	UFUNCTION() void OnServerConnectClicked();
	UFUNCTION() void OnServerExitClicked();

	UPROPERTY(Transient)
	TObjectPtr<UEditableTextBox> IdBox;

	UPROPERTY(Transient)
	TObjectPtr<UEditableTextBox> PasswordBox;

	UPROPERTY(Transient)
	TObjectPtr<UButton> LoginButton;

	UPROPERTY(Transient)
	TObjectPtr<UCheckBox> SaveAccountCheck;

	/** LXJ-556: selected server row (0-based; default row 0 = 剑啸苍穹(新服), yellow). */
	int32 SelectedServerIndex = 0;

	/** LXJ-525: title-bar drag state (#MOVEABLE 1). */
	bool bDialogDragging = false;
	FVector2D DialogDragStartMouse = FVector2D::ZeroVector;
	FVector2D DialogDragStartPosition = FVector2D::ZeroVector;
};
