// LXJ-721 (P4-01): versioned local replica persistence.
//
// Everything here writes only under the project's own Saved/SaveGames (USaveGame) and the project's
// own Saved/LXJLoginAccount.txt legacy account file. It never touches an original-client save or any
// server protocol, and the original client's persistence format/timing remains unknown (B10).

#pragma once

#include "CoreMinimal.h"
#include "LXJCharacterDef.h"

class ULXJSaveGame;
class ULXJSettingsSaveGame;

namespace LXJOfflineSave
{
	/** Result of a load/migration/save. Names are stable lowercase tokens used in logs and ledgers. */
	enum class EStatus : uint8
	{
		NotFound,            // no slot (and no legacy file) existed
		Ok,                  // loaded the current schema as-is
		Migrated,            // loaded an older schema (or legacy text file) and persisted the current schema
		RecoveredFromBackup, // the main slot was missing/corrupt; data came from the backup slot
		FutureVersion,       // stored version is newer than this build understands; refused, not overwritten
		Corrupt,             // main slot unreadable and no usable backup
		SaveFailed           // could not write the slot
	};

	const TCHAR* StatusName(EStatus Status);

	/** Canonical local slot names and paths (Saved/SaveGames/<slot>.sav). */
	FString RosterSlotName();
	FString RosterBackupSlotName();
	FString SettingsSlotName();
	FString LegacyAccountFilePath();
	FString SlotFilePath(const FString& Slot);

	/**
	 * Pure migration of a loaded/new roster save in place (v0 -> v1): clamp levels to 1..MaxLevel,
	 * truncate to ULXJFlowSubsystem::MaxCharacterSlots, repair SelectedIndex (0 when non-empty,
	 * INDEX_NONE when empty) and write Version. FutureVersion = stored schema is newer; the object is
	 * left untouched in that case.
	 */
	EStatus MigrateRoster(ULXJSaveGame& Save);

	/** Pure migration of a loaded/new settings save in place (v0 -> v1). */
	EStatus MigrateSettings(ULXJSettingsSaveGame& Save);

	/**
	 * Loads the roster from explicit slots. Main slot first; a missing or unreadable main slot falls
	 * back to the backup slot and rewrites the main slot. A migrated or recovered result is persisted
	 * back through SaveRosterToSlots. Old main slots are copied to the backup slot before being
	 * overwritten, so a corrupt write never destroys the last good copy.
	 */
	EStatus LoadRosterFromSlots(const FString& Slot, const FString& BackupSlot,
		TArray<FLXJCharacterDef>& OutCharacters, int32& OutSelectedIndex);

	/** Writes a versioned roster save, first copying a still-readable main slot to the backup slot. */
	EStatus SaveRosterToSlots(const FString& Slot, const FString& BackupSlot,
		const TArray<FLXJCharacterDef>& Characters, int32 SelectedIndex);

	/**
	 * Loads the settings slot. When the slot is missing and LegacyTextPath exists with a non-empty
	 * account name, the legacy LXJ-561 text file is migrated into a settings save and deleted.
	 * Never reads or writes passwords.
	 */
	EStatus LoadSettingsFromSlot(const FString& Slot, const FString& LegacyTextPath,
		FString& OutAccountName, bool& bOutRemember);

	EStatus SaveSettingsToSlot(const FString& Slot, const FString& AccountName, bool bRemember);

	/** Deletes the settings slot file (and the legacy text file if present). true = something was removed. */
	bool ClearSettingsSlot(const FString& Slot, const FString& LegacyTextPath);

	/** Real local slots: LXJCharacters / LXJCharactersBackup / LXJOfflineSettings. */
	EStatus LoadRoster(TArray<FLXJCharacterDef>& OutCharacters, int32& OutSelectedIndex);
	EStatus SaveRoster(const TArray<FLXJCharacterDef>& Characters, int32 SelectedIndex);
	EStatus LoadSettings(FString& OutAccountName, bool& bOutRemember);
	EStatus SaveSettings(const FString& AccountName, bool bRemember);
	bool ClearSettings();
}
