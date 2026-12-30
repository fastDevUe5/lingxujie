// P2-03 original UI panel sample (LXJ-716): official UMG static sample built from
// verified-decoded InterfaceScript tokens (Assets/OriginalClient/converted/p2/ui/source-contract.json).
//
// Why C++: WidgetTree is a protected, non-reflected member of UWidgetBlueprint
// (Engine/Source/Editor/UnrealEd/Public/BaseWidgetBlueprint.h:16-17) and WidgetTree::ConstructWidget
// is a C++ template (Engine/Source/Runtime/UMG/Public/Blueprint/WidgetTree.h:106), so Python cannot
// build the tree. The project already builds every UMG panel this way (LXJSelectWidget.h,
// LXJCreationWidget.h). The tree here is data-driven from the official UDataTable row struct; the
// Unity-style mapping from decoded block types to UMG widget classes is a documented presentation
// mapping, not a claim about original client semantics.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "Blueprint/UserWidget.h"
#include "LXJOriginalPanelWidget.generated.h"

USTRUCT(BlueprintType)
struct FLXJOriginalPanelRow : public FTableRowBase
{
	GENERATED_BODY()

	/** UMG widget class name: CanvasPanel, TextBlock or MultiLineEditableText. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "OriginalPanel")
	FString WidgetClass;

	/** Text shown by the widget: the verified #ID token itself, never a guessed display string. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "OriginalPanel")
	FString DisplayText;

	/** Decoded InterfaceScript block type token (e.g. STATIC, TEXTAREA). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "OriginalPanel")
	FString SourceBlockType;

	/** Decoded #ID token of the block. RowName is the same token. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "OriginalPanel")
	FString SourceId;

	/** Evidence grade recorded in the source contract (verified_by_decode, holdout, ...). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "OriginalPanel")
	FString EvidenceGrade;
};

UCLASS(BlueprintType)
class LINGXUJIE_API ULXJOriginalPanelWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	/** Official DataTable used to build the static tree; defaults to the P2-03 sample table. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "OriginalPanel")
	TObjectPtr<UDataTable> PanelDataTable;

	/** Ensures WidgetTree exists and builds the static tree from PanelDataTable. */
	void EnsureStaticTree();

	/** Reads the current WidgetTree back as JSON (class, name, text, parent per widget). */
	FString ReadStaticTreeJson() const;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;

private:
	void BuildStaticTree();
};

UCLASS()
class LINGXUJIE_API ULXJOriginalPanelLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Official readback entry (headless-safe): creates a transient instance of WidgetClass (must be a
	 * ULXJOriginalPanelWidget subclass or null for the native class), runs Initialize + tree build
	 * without creating Slate widgets, and returns the readback JSON string.
	 */
	UFUNCTION(BlueprintCallable, Category = "OriginalPanel")
	static FString ReadPanelStaticTree(UClass* WidgetClass);
};
