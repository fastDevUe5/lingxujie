// Minimal UMG placeholder for the character-select scene.
//
// The real client select screen has a slot list and a character preview; this scene is still a bare
// map. The prompt only makes the existing select -> world / select -> login flow readable and
// keyboard-accessible; it is NOT the original select UI. It is built in C++ for the same reason as
// the creation panel: no Widget Blueprint to keep in sync, and the front-end screens have no UI logic
// of their own yet (Docs/CREATION-UI-ORIGINAL.md section 9).

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "LXJSelectWidget.generated.h"

class UTextBlock;

UCLASS()
class LINGXUJIE_API ULXJSelectWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** Reads the committed definition from the flow subsystem and updates the two lines. */
	void RefreshFromFlow();

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;

private:
	void BuildTree();

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> NameText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> HintText;
};
