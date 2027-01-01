#include "LXJOfflineSave.h"

#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "LXJFlowSubsystem.h"
#include "LXJSaveGame.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
	constexpr int32 LocalSlotUserIndex = 0;

	void EnsureSlotDirectory(const FString& Slot)
	{
		const FString Directory = FPaths::GetPath(LXJOfflineSave::SlotFilePath(Slot));
		if (!Directory.IsEmpty())
		{
			IFileManager::Get().MakeDirectory(*Directory, true);
		}
	}

	// Engine GameplayStatics.cpp:87/89-103: FSaveGameHeader starts with the file-type tag and the save file
	// version. UGameplayStatics::LoadGameFromMemory (GameplayStatics.cpp:2457) deserializes the class name
	// without bounds checks, so handing it a non-save file crashes the FName table
	// (UnrealNames.cpp:3281, observed 2026-12-30 in LXJOfflineSaveRosterSlotTest). LoadDataFromSlot +
	// LoadGameFromMemory are the official wrappers LoadGameFromSlot itself uses (GameplayStatics.cpp:2536-2546);
	// we only refuse buffers that cannot be one of our engine save files before calling the official loader.
	bool IsReadableSaveBuffer(const TArray<uint8>& Bytes, const UClass* ExpectedClass, const FString& Slot)
	{
		if (Bytes.Num() < 8 || !ExpectedClass)
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] OFFLINE_SAVE: unreadable slot buffer refused before deserialize slot=%s bytes=%d"), *Slot, Bytes.Num());
			return false;
		}
		int32 Tag = 0;
		int32 FileVersion = 0;
		FMemory::Memcpy(&Tag, Bytes.GetData(), sizeof(Tag));
		FMemory::Memcpy(&FileVersion, Bytes.GetData() + sizeof(Tag), sizeof(FileVersion));
		constexpr int32 EngineSaveGameFileTypeTag = 0x53415647; // "GVAS" (GameplayStatics.cpp:87)
		constexpr int32 EngineSaveGameLatestFileVersion = 3;    // FSaveGameFileVersion::LatestVersion, UE 5.8
		const bool bHeaderOk = Tag == EngineSaveGameFileTypeTag && FileVersion >= 1 && FileVersion <= EngineSaveGameLatestFileVersion;
		const FString ClassPath = ExpectedClass->GetPathName();
		const FTCHARToUTF8 ClassPathAnsi(*ClassPath);
		const int32 ClassPathLength = ClassPathAnsi.Length();
		const int32 SearchLimit = FMath::Min(4096, Bytes.Num() - ClassPathLength);
		bool bClassNameFound = false;
		for (int32 Index = 0; ClassPathLength > 0 && Index <= SearchLimit; ++Index)
		{
			if (FMemory::Memcmp(Bytes.GetData() + Index, ClassPathAnsi.Get(), ClassPathLength) == 0)
			{
				bClassNameFound = true;
				break;
			}
		}
		if (!bHeaderOk || !bClassNameFound)
		{
			UE_LOG(LogTemp, Log, TEXT("[LingXuJie] OFFLINE_SAVE: unreadable slot buffer refused before deserialize slot=%s bytes=%d tag=0x%08x version=%d expected=%s class_found=%d"),
				*Slot, Bytes.Num(), static_cast<uint32>(Tag), FileVersion, *ClassPath, bClassNameFound ? 1 : 0);
			return false;
		}
		return true;
	}

	template <typename TSaveGame>
	TSaveGame* LoadVerifiedSlotObject(const FString& Slot)
	{
		if (Slot.IsEmpty() || !UGameplayStatics::DoesSaveGameExist(Slot, LocalSlotUserIndex))
		{
			return nullptr;
		}
		TArray<uint8> Bytes;
		if (!UGameplayStatics::LoadDataFromSlot(Bytes, Slot, LocalSlotUserIndex))
		{
			return nullptr;
		}
		if (!IsReadableSaveBuffer(Bytes, TSaveGame::StaticClass(), Slot))
		{
			return nullptr;
		}
		return Cast<TSaveGame>(UGameplayStatics::LoadGameFromMemory(Bytes));
	}

	/** Copy a still-readable main roster slot to the backup slot. Unreadable mains never overwrite the backup. */
	void BackupMainSlotIfReadable(const FString& Slot, const FString& BackupSlot)
	{
		if (Slot.IsEmpty() || BackupSlot.IsEmpty() || Slot.Equals(BackupSlot, ESearchCase::IgnoreCase))
		{
			return;
		}
		if (ULXJSaveGame* Existing = LoadVerifiedSlotObject<ULXJSaveGame>(Slot))
		{
			if (LXJOfflineSave::MigrateRoster(*Existing) != LXJOfflineSave::EStatus::FutureVersion)
			{
				EnsureSlotDirectory(BackupSlot);
				UGameplayStatics::SaveGameToSlot(Existing, BackupSlot, LocalSlotUserIndex);
			}
		}
	}
}

namespace LXJOfflineSave
{
	const TCHAR* StatusName(EStatus Status)
	{
		switch (Status)
		{
		case EStatus::NotFound: return TEXT("not_found");
		case EStatus::Ok: return TEXT("ok");
		case EStatus::Migrated: return TEXT("migrated");
		case EStatus::RecoveredFromBackup: return TEXT("recovered_from_backup");
		case EStatus::FutureVersion: return TEXT("future_version");
		case EStatus::Corrupt: return TEXT("corrupt");
		case EStatus::SaveFailed: return TEXT("save_failed");
		default: return TEXT("unknown");
		}
	}

	FString RosterSlotName() { return TEXT("LXJCharacters"); }
	FString RosterBackupSlotName() { return TEXT("LXJCharactersBackup"); }
	FString SettingsSlotName() { return TEXT("LXJOfflineSettings"); }

	FString LegacyAccountFilePath()
	{
		// LXJ-561 wrote the remembered account name here; LXJ-721 migrates it into LXJOfflineSettings.
		return FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("LXJLoginAccount.txt"));
	}

	FString SlotFilePath(const FString& Slot)
	{
		return FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("SaveGames"), Slot + TEXT(".sav"));
	}

	EStatus MigrateRoster(ULXJSaveGame& Save)
	{
		if (Save.Version > ULXJSaveGame::CurrentVersion)
		{
			return EStatus::FutureVersion;
		}
		const bool bWasLegacy = Save.Version < ULXJSaveGame::CurrentVersion;
		for (FLXJCharacterDef& Definition : Save.Characters)
		{
			Definition.Level = Definition.ClampedLevel();
		}
		if (Save.Characters.Num() > ULXJFlowSubsystem::MaxCharacterSlots)
		{
			Save.Characters.SetNum(ULXJFlowSubsystem::MaxCharacterSlots);
		}
		// LXJ-782 (schema v2): standpoint slots 0..4 are unique per character. v0/v1 saves predate
		// FLXJCharacterDef::Standpoint (the field reads as 0 for every entry): assign by roster order
		// (the compact convention those saves were written with). A v2 save keeps its holes; only a
		// duplicate or out-of-range standpoint is repaired to the first free slot.
		{
			const bool bStandpointsWereAbsent = Save.Version < 2;
			bool Used[ULXJFlowSubsystem::MaxCharacterSlots] = { false, false, false, false, false };
			for (int32 Index = 0; Index < Save.Characters.Num(); ++Index)
			{
				FLXJCharacterDef& Definition = Save.Characters[Index];
				int32 Slot = bStandpointsWereAbsent ? Index : static_cast<int32>(Definition.Standpoint);
				if (Slot < 0 || Slot >= ULXJFlowSubsystem::MaxCharacterSlots || Used[Slot])
				{
					int32 Free = 0;
					while (Free < ULXJFlowSubsystem::MaxCharacterSlots && Used[Free])
					{
						++Free;
					}
					Slot = FMath::Min(Free, ULXJFlowSubsystem::MaxCharacterSlots - 1);
				}
				Definition.Standpoint = static_cast<uint8>(Slot);
				Used[Slot] = true;
			}
		}
		if (Save.Characters.Num() == 0)
		{
			Save.SelectedIndex = INDEX_NONE;
		}
		else if (!Save.Characters.IsValidIndex(Save.SelectedIndex))
		{
			Save.SelectedIndex = 0;
		}
		Save.Version = ULXJSaveGame::CurrentVersion;
		return bWasLegacy ? EStatus::Migrated : EStatus::Ok;
	}

	EStatus MigrateSettings(ULXJSettingsSaveGame& Save)
	{
		if (Save.Version > ULXJSettingsSaveGame::CurrentVersion)
		{
			return EStatus::FutureVersion;
		}
		const bool bWasLegacy = Save.Version < ULXJSettingsSaveGame::CurrentVersion;
		Save.AccountName.TrimStartAndEndInline();
		if (Save.AccountName.IsEmpty())
		{
			Save.bRememberAccount = false;
		}
		Save.Version = ULXJSettingsSaveGame::CurrentVersion;
		return bWasLegacy ? EStatus::Migrated : EStatus::Ok;
	}

	EStatus SaveRosterToSlots(const FString& Slot, const FString& BackupSlot,
		const TArray<FLXJCharacterDef>& Characters, int32 SelectedIndex)
	{
		if (Slot.IsEmpty())
		{
			return EStatus::SaveFailed;
		}
		BackupMainSlotIfReadable(Slot, BackupSlot);

		ULXJSaveGame* Save = Cast<ULXJSaveGame>(
			UGameplayStatics::CreateSaveGameObject(ULXJSaveGame::StaticClass()));
		if (!Save)
		{
			return EStatus::SaveFailed;
		}
		Save->Version = ULXJSaveGame::CurrentVersion;
		Save->Characters = Characters;
		Save->SelectedIndex = SelectedIndex;

		EnsureSlotDirectory(Slot);
		const bool bSaved = UGameplayStatics::SaveGameToSlot(Save, Slot, LocalSlotUserIndex);
		return bSaved ? EStatus::Ok : EStatus::SaveFailed;
	}

	EStatus LoadRosterFromSlots(const FString& Slot, const FString& BackupSlot,
		TArray<FLXJCharacterDef>& OutCharacters, int32& OutSelectedIndex)
	{
		OutCharacters.Reset();
		OutSelectedIndex = INDEX_NONE;

		const bool bMainExists = !Slot.IsEmpty() && UGameplayStatics::DoesSaveGameExist(Slot, LocalSlotUserIndex);
		ULXJSaveGame* Main = LoadVerifiedSlotObject<ULXJSaveGame>(Slot);
		if (Main)
		{
			const EStatus MainStatus = MigrateRoster(*Main);
			if (MainStatus == EStatus::FutureVersion)
			{
				// A newer build wrote this slot: refuse instead of resurrecting an older backup.
				return EStatus::FutureVersion;
			}
			OutCharacters = Main->Characters;
			OutSelectedIndex = Main->SelectedIndex;
			if (MainStatus == EStatus::Migrated)
			{
				SaveRosterToSlots(Slot, BackupSlot, OutCharacters, OutSelectedIndex);
			}
			return MainStatus;
		}

		// Main missing or unreadable: fall back to the backup slot.
		ULXJSaveGame* Backup = LoadVerifiedSlotObject<ULXJSaveGame>(BackupSlot);
		if (Backup)
		{
			if (MigrateRoster(*Backup) == EStatus::FutureVersion)
			{
				return EStatus::FutureVersion;
			}
			OutCharacters = Backup->Characters;
			OutSelectedIndex = Backup->SelectedIndex;
			// Rewrite the main slot from the recovered data (the unreadable main does not replace the backup).
			SaveRosterToSlots(Slot, BackupSlot, OutCharacters, OutSelectedIndex);
			return EStatus::RecoveredFromBackup;
		}

		return bMainExists ? EStatus::Corrupt : EStatus::NotFound;
	}

	EStatus SaveSettingsToSlot(const FString& Slot, const FString& AccountName, bool bRemember)
	{
		if (Slot.IsEmpty())
		{
			return EStatus::SaveFailed;
		}
		ULXJSettingsSaveGame* Save = Cast<ULXJSettingsSaveGame>(
			UGameplayStatics::CreateSaveGameObject(ULXJSettingsSaveGame::StaticClass()));
		if (!Save)
		{
			return EStatus::SaveFailed;
		}
		FString Trimmed = AccountName;
		Trimmed.TrimStartAndEndInline();
		Save->Version = ULXJSettingsSaveGame::CurrentVersion;
		Save->AccountName = Trimmed;
		Save->bRememberAccount = bRemember && !Trimmed.IsEmpty();
		EnsureSlotDirectory(Slot);
		const bool bSaved = UGameplayStatics::SaveGameToSlot(Save, Slot, LocalSlotUserIndex);
		return bSaved ? EStatus::Ok : EStatus::SaveFailed;
	}

	EStatus LoadSettingsFromSlot(const FString& Slot, const FString& LegacyTextPath,
		FString& OutAccountName, bool& bOutRemember)
	{
		OutAccountName.Reset();
		bOutRemember = false;

		const bool bSlotExists = !Slot.IsEmpty() && UGameplayStatics::DoesSaveGameExist(Slot, LocalSlotUserIndex);
		ULXJSettingsSaveGame* Save = LoadVerifiedSlotObject<ULXJSettingsSaveGame>(Slot);
		if (Save)
		{
			const EStatus Status = MigrateSettings(*Save);
			if (Status == EStatus::FutureVersion)
			{
				return EStatus::FutureVersion;
			}
			OutAccountName = Save->AccountName;
			bOutRemember = Save->bRememberAccount && !OutAccountName.IsEmpty();
			if (Status == EStatus::Migrated)
			{
				SaveSettingsToSlot(Slot, OutAccountName, bOutRemember);
			}
			return Status;
		}

		// No readable settings slot: migrate the pre-version LXJ-561 plain-text account file once.
		if (!LegacyTextPath.IsEmpty() && IFileManager::Get().FileExists(*LegacyTextPath))
		{
			FString LegacyAccount;
			const bool bRead = FFileHelper::LoadFileToString(LegacyAccount, *LegacyTextPath);
			LegacyAccount.TrimStartAndEndInline();
			if (bRead && !LegacyAccount.IsEmpty())
			{
				const EStatus SaveStatus = SaveSettingsToSlot(Slot, LegacyAccount, true);
				if (SaveStatus == EStatus::Ok)
				{
					IFileManager::Get().Delete(*LegacyTextPath, false, true, true);
					OutAccountName = LegacyAccount;
					bOutRemember = true;
					return EStatus::Migrated;
				}
				return SaveStatus;
			}
		}

		return bSlotExists ? EStatus::Corrupt : EStatus::NotFound;
	}

	bool ClearSettingsSlot(const FString& Slot, const FString& LegacyTextPath)
	{
		bool bRemoved = false;
		IFileManager& FileManager = IFileManager::Get();
		if (!Slot.IsEmpty())
		{
			const FString SlotPath = SlotFilePath(Slot);
			if (FileManager.FileExists(*SlotPath))
			{
				bRemoved |= FileManager.Delete(*SlotPath, false, true, true);
			}
		}
		if (!LegacyTextPath.IsEmpty() && FileManager.FileExists(*LegacyTextPath))
		{
			bRemoved |= FileManager.Delete(*LegacyTextPath, false, true, true);
		}
		return bRemoved;
	}

	EStatus LoadRoster(TArray<FLXJCharacterDef>& OutCharacters, int32& OutSelectedIndex)
	{
		return LoadRosterFromSlots(RosterSlotName(), RosterBackupSlotName(), OutCharacters, OutSelectedIndex);
	}

	EStatus SaveRoster(const TArray<FLXJCharacterDef>& Characters, int32 SelectedIndex)
	{
		return SaveRosterToSlots(RosterSlotName(), RosterBackupSlotName(), Characters, SelectedIndex);
	}

	EStatus LoadSettings(FString& OutAccountName, bool& bOutRemember)
	{
		return LoadSettingsFromSlot(SettingsSlotName(), LegacyAccountFilePath(), OutAccountName, bOutRemember);
	}

	EStatus SaveSettings(const FString& AccountName, bool bRemember)
	{
		return SaveSettingsToSlot(SettingsSlotName(), AccountName, bRemember);
	}

	bool ClearSettings()
	{
		return ClearSettingsSlot(SettingsSlotName(), LegacyAccountFilePath());
	}
}
