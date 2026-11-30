// The creation panel as a placeable actor.
//
// Why an actor class: a world-space UWidgetComponent must own its widget at the component level. Creating a
// UUserWidget from editor Python and saving the map crashed the editor with "World Memory Leaks"
// (2026-11-30), while a component created in the constructor (CDO) and placed as a map instance serialises
// cleanly and is visible in the editor viewport without PIE.
//
// The GameMode reuses the instance tagged CreationPanel; the runtime spawn is only a fallback.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LXJCharMakePanelActor.generated.h"

class ULXJCreationWidget;
class UWidgetComponent;

UCLASS()
class LINGXUJIE_API ALXJCharMakePanelActor : public AActor
{
	GENERATED_BODY()

public:
	ALXJCharMakePanelActor();

	/** The widget the panel renders; null until the component has initialised it. */
	ULXJCreationWidget* GetCreationWidget() const;

	UWidgetComponent* GetPanelComponent() const { return Panel; }

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

private:
	/** Hands the option DataTable to the widget; called both in the editor and at PIE start. */
	void BindOptionTable();

	UPROPERTY(VisibleAnywhere, Category = "Creation")
	TObjectPtr<UWidgetComponent> Panel;
};
