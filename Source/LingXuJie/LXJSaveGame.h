// Local replica saves for the front-end (LXJ-566, versioned by LXJ-721).
//
// Local replication only: the original client's account/persistence protocol is not known, so this
// stores the character definitions and the remembered account name in normal UE SaveGame objects
// (USaveGame) in the local Saved/SaveGames folder. It is not a server protocol and must not be
// described as one.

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
	/**
	 * Schema version of the roster save. 0 = the pre-version LXJ-566 save (no Version field, no backup
	 * slot); 1 = versioned save written by LXJOfflineSave (with backup slot and explicit version);
	 * 2 = LXJ-782 adds FLXJCharacterDef::Standpoint (standpoint slot 0..4; v0/v1 migrate by order).
	 */
	static constexpr int32 CurrentVersion = 2;

	/** Stored schema version. Default 0 so an old save without this field reads as legacy. */
	UPROPERTY()
	int32 Version = 0;

	/** Up to ULXJFlowSubsystem::MaxCharacterSlots character definitions, in slot order. */
	UPROPERTY()
	TArray<FLXJCharacterDef> Characters;

	/** Index of the selected slot, or INDEX_NONE when the roster is empty. */
	UPROPERTY()
	int32 SelectedIndex = INDEX_NONE;
};

/**
 * LXJ-721: local settings save. It remembers the account NAME the login dialog's 保存账号 checkbox
 * asked to keep (never a password or a second-password code). It replaces the LXJ-561 plain-text
 * Saved/LXJLoginAccount.txt file, which is migrated once and then deleted.
 */
UCLASS()
class LINGXUJIE_API ULXJSettingsSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/** Schema version of the settings save. Default 0 so an object without the field reads as legacy. */
	static constexpr int32 CurrentVersion = 1;

	UPROPERTY()
	int32 Version = 0;

	/** Remembered account name. Empty when nothing is remembered. */
	UPROPERTY()
	FString AccountName;

	/** Whether the login dialog should restore AccountName and keep 保存账号 checked. */
	UPROPERTY()
	bool bRememberAccount = false;
};
