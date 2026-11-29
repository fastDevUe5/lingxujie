// The character-creation screen's own HUD: the client's $CHARMAKEDLG panel, drawn on Canvas.
//
// Layout is taken from the client's own script (moxiang-study/tables/Image_InterfaceScript_CharMakeNewDlg.bin.csv),
// which is a 1024x768 design: panel 251x389 at the right edge, rows at fixed offsets inside it. Every row
// here uses those offsets times one scale factor, so the panel keeps its proportions at any resolution.
//
// The option labels come from the generated table (LXJCharMakeOptionsData.h), which is rebuilt from the
// client's char_make_options.csv - the screen never hard-codes a style name.
//
// What this skeleton does NOT do yet (next block): a text-entry name field, the cloth/boot rows the client
// hides, the top/bottom login bars, and swapping the actual hair/face meshes on the preview character.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "LXJCharacterDef.h"
#include "LXJCharMakeHUD.generated.h"

UCLASS()
class LINGXUJIE_API ALXJCharMakeHUD : public AHUD
{
	GENERATED_BODY()

public:
	ALXJCharMakeHUD();

	virtual void DrawHUD() override;

	/** The definition the panel currently represents; also what Enter commits. */
	UFUNCTION(BlueprintPure, Category = "Creation")
	FLXJCharacterDef GetDefinition() const;

	/** Row order matches the client's dialog: sex, hair, face, weapon, height, build. */
	UPROPERTY(BlueprintReadOnly, Category = "Creation")
	int32 SelectedRow = 0;

protected:
	virtual void BeginPlay() override;

private:
	void PollInput();
	void ChangeValue(int32 Delta);
	void Commit();
	void ResetToDefaults();

	void DrawPanel();
	void DrawRowLabel(const FString& Text, float X, float Y, float Scale);
	void DrawRowValue(const FString& Text, float X, float Y, float Width, bool bSelected, float Scale);
	void DrawArrow(float X, float Y, float Scale, float Direction, bool bSelected);
	void DrawSlider(float X, float Y, float Width, float Height, float Value, bool bSelected, float Scale);
	void DrawButton(const FString& Text, float X, float Y, float Width, float ButtonHeight, bool bHighlight,
					float Scale);

	FString NameText = FString::FromInt(0);
	uint8 Sex = 0;
	uint8 Hair = 0;
	uint8 Face = 0;
	uint8 Weapon = 0;
	float Height = 0.5f;
	float Build = 0.5f;

	/** Design-space scale for this frame (1024x768 -> canvas). */
	float Scale = 1.f;
	float PanelX = 0.f;
	float PanelY = 0.f;
	float PanelW = 0.f;
	float PanelH = 0.f;

	/** Edge detection for the polled keys, same hand as the rest of the project. */
	bool bKeyHeld[6] = { false, false, false, false, false, false };
};
