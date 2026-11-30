#include "LXJCharMakePanelActor.h"

#include "Components/WidgetComponent.h"
#include "LXJCreationWidget.h"

ALXJCharMakePanelActor::ALXJCharMakePanelActor()
{
	PrimaryActorTick.bCanEverTick = false;

	Panel = CreateDefaultSubobject<UWidgetComponent>(TEXT("Panel"));
	SetRootComponent(Panel);

	// World space so the panel sits next to the character and is visible in the editor viewport. 520x560 slate
	// units at 0.34 scale is ~177x190 cm, the client's 251x389 dialog next to a ~170 cm figure.
	Panel->SetWidgetSpace(EWidgetSpace::World);
	Panel->SetDrawSize(FVector2D(520.f, 560.f));
	Panel->SetRelativeScale3D(FVector(0.34f));
	Panel->SetTwoSided(true);
	Panel->SetBlendMode(EWidgetBlendMode::Transparent);
	Panel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Panel->SetWidgetClass(ULXJCreationWidget::StaticClass());

	Tags.Add(FName(TEXT("CreationPanel")));
}

ULXJCreationWidget* ALXJCharMakePanelActor::GetCreationWidget() const
{
	return Panel ? Cast<ULXJCreationWidget>(Panel->GetWidget()) : nullptr;
}
