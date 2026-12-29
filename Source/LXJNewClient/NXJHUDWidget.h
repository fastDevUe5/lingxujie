#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "Widgets/SWidget.h"
#include "NXJHUDWidget.generated.h"

class UTextBlock;

/** Native UMG HUD: builds its widget tree in C++ and polls gameplay/save state each tick. */
UCLASS()
class LXJNEWCLIENT_API UNXJHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	void BuildTree();
	UTextBlock* AddLine(class UVerticalBox* Column, const FString& Text, int32 FontSize, const FLinearColor& Color);

	UPROPERTY()
	TObjectPtr<UTextBlock> HealthText;

	UPROPERTY()
	TObjectPtr<UTextBlock> TargetText;

	UPROPERTY()
	TObjectPtr<UTextBlock> CountText;

	UPROPERTY()
	TObjectPtr<UTextBlock> StatusText;

	UPROPERTY()
	TObjectPtr<UTextBlock> HelpText;
};
