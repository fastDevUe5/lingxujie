// Local replica save for the front-end character roster (LXJ-566).
//
// Local replication only: the original client's account/persistence protocol is not known, so this
// stores the character definitions in a normal UE SaveGame object (USaveGame) in the local
// Saved/SaveGames folder. It is not a server protocol and must not be described as one.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "LXJCharacterDef.h"
#include "LXJSaveGame.generated.h"

UCLASS()
class LINGXUJIE_API ULXJSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/** Up to ULXJFlowSubsystem::MaxCharacterSlots character definitions, in slot order. */
	UPROPERTY()
	TArray<FLXJCharacterDef> Characters;

	/** Index of the selected slot, or INDEX_NONE when the roster is empty. */
	UPROPERTY()
	int32 SelectedIndex = INDEX_NONE;
};
