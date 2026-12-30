#include "Misc/AutomationTest.h"

#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "LXJOfflineSave.h"
#include "LXJSaveGame.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

#if WITH_DEV_AUTOMATION_TESTS

// LXJ-721 (P4-01): tests for the versioned local replica saves (LXJSaveGame.h, LXJOfflineSave.h/.cpp).
// They exercise schema migration, future-version refusal, backup fallback on a corrupt main slot, the
// settings round-trip and the one-time migration of the LXJ-561 plain-text account file. All slot tests
// use test-only slot names under Saved/SaveGames so they never touch the real LXJCharacters /
// LXJOfflineSettings slots. Nothing here proves the original client's persistence format or timing.

namespace
{
	FString SaveTestSlotPath(const FString& Slot)
	{
		return LXJOfflineSave::SlotFilePath(Slot);
	}

	void RemoveSaveTestFile(const FString& FilePath)
	{
		if (IFileManager::Get().FileExists(*FilePath))
		{
			IFileManager::Get().Delete(*FilePath, false, true, true);
		}
	}

	FLXJCharacterDef MakeSaveTestCharacter(const TCHAR* Name, int32 Level)
	{
		FLXJCharacterDef Definition;
		Definition.Name = Name;
		Definition.Level = Level;
		return Definition;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJOfflineSaveRosterMigrationTest, "LingXuJie.OfflineSave.RosterMigration",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJOfflineSaveRosterMigrationTest::RunTest(const FString& Parameters)
{
	// Legacy v0 roster: no Version field, 7 entries, bad levels and an out-of-range selection.
	ULXJSaveGame* Legacy = Cast<ULXJSaveGame>(UGameplayStatics::CreateSaveGameObject(ULXJSaveGame::StaticClass()));
	TestNotNull(TEXT("legacy save object created"), Legacy);
	if (!Legacy)
	{
		return false;
	}
	TestEqual(TEXT("new object starts as legacy v0"), Legacy->Version, 0);
	for (int32 Index = 0; Index < 7; ++Index)
	{
		Legacy->Characters.Add(MakeSaveTestCharacter(*FString::Printf(TEXT("char%d"), Index), Index == 0 ? 999 : (Index == 1 ? -5 : 30 + Index)));
	}
	Legacy->SelectedIndex = 99;
	const LXJOfflineSave::EStatus Migrated = LXJOfflineSave::MigrateRoster(*Legacy);
	TestEqual(TEXT("v0 roster reports Migrated"), static_cast<int32>(Migrated), static_cast<int32>(LXJOfflineSave::EStatus::Migrated));
	TestEqual(TEXT("migrated roster is version 1"), Legacy->Version, ULXJSaveGame::CurrentVersion);
	TestEqual(TEXT("roster truncated to five slots"), Legacy->Characters.Num(), 5);
	TestEqual(TEXT("level 999 clamped to 60"), Legacy->Characters[0].Level, 60);
	TestEqual(TEXT("level -5 clamped to 1"), Legacy->Characters[1].Level, 1);
	TestEqual(TEXT("invalid selection repaired to 0"), Legacy->SelectedIndex, 0);

	// Already-current roster keeps its selection.
	Legacy->Version = ULXJSaveGame::CurrentVersion;
	Legacy->SelectedIndex = 3;
	const LXJOfflineSave::EStatus Current = LXJOfflineSave::MigrateRoster(*Legacy);
	TestEqual(TEXT("current roster reports Ok"), static_cast<int32>(Current), static_cast<int32>(LXJOfflineSave::EStatus::Ok));
	TestEqual(TEXT("valid selection kept"), Legacy->SelectedIndex, 3);

	// A newer schema is refused and left untouched.
	ULXJSaveGame* Future = Cast<ULXJSaveGame>(UGameplayStatics::CreateSaveGameObject(ULXJSaveGame::StaticClass()));
	TestNotNull(TEXT("future save object created"), Future);
	if (Future)
	{
		Future->Version = ULXJSaveGame::CurrentVersion + 1;
		Future->Characters.Add(MakeSaveTestCharacter(TEXT("future"), 999));
		Future->SelectedIndex = 0;
		const LXJOfflineSave::EStatus FutureStatus = LXJOfflineSave::MigrateRoster(*Future);
		TestEqual(TEXT("future roster refused"), static_cast<int32>(FutureStatus), static_cast<int32>(LXJOfflineSave::EStatus::FutureVersion));
		TestEqual(TEXT("future version untouched"), Future->Version, ULXJSaveGame::CurrentVersion + 1);
		TestEqual(TEXT("future roster not modified"), Future->Characters[0].Level, 999);
	}

	// Empty legacy roster: selection becomes INDEX_NONE.
	ULXJSaveGame* Empty = Cast<ULXJSaveGame>(UGameplayStatics::CreateSaveGameObject(ULXJSaveGame::StaticClass()));
	TestNotNull(TEXT("empty save object created"), Empty);
	if (Empty)
	{
		Empty->SelectedIndex = 2;
		LXJOfflineSave::MigrateRoster(*Empty);
		TestEqual(TEXT("empty roster selection is INDEX_NONE"), Empty->SelectedIndex, INDEX_NONE);
		TestEqual(TEXT("empty roster version 1"), Empty->Version, ULXJSaveGame::CurrentVersion);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJOfflineSaveSettingsMigrationTest, "LingXuJie.OfflineSave.SettingsMigration",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJOfflineSaveSettingsMigrationTest::RunTest(const FString& Parameters)
{
	ULXJSettingsSaveGame* Settings = Cast<ULXJSettingsSaveGame>(
		UGameplayStatics::CreateSaveGameObject(ULXJSettingsSaveGame::StaticClass()));
	TestNotNull(TEXT("settings save object created"), Settings);
	if (!Settings)
	{
		return false;
	}
	Settings->AccountName = TEXT("  hero  ");
	Settings->bRememberAccount = true;
	const LXJOfflineSave::EStatus Migrated = LXJOfflineSave::MigrateSettings(*Settings);
	TestEqual(TEXT("v0 settings reports Migrated"), static_cast<int32>(Migrated), static_cast<int32>(LXJOfflineSave::EStatus::Migrated));
	TestEqual(TEXT("settings version 1"), Settings->Version, ULXJSettingsSaveGame::CurrentVersion);
	TestEqual(TEXT("account trimmed"), Settings->AccountName, FString(TEXT("hero")));
	TestTrue(TEXT("remember flag kept for a non-empty name"), Settings->bRememberAccount);

	Settings->Version = ULXJSettingsSaveGame::CurrentVersion;
	TestEqual(TEXT("current settings reports Ok"), static_cast<int32>(LXJOfflineSave::MigrateSettings(*Settings)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));

	ULXJSettingsSaveGame* EmptyName = Cast<ULXJSettingsSaveGame>(
		UGameplayStatics::CreateSaveGameObject(ULXJSettingsSaveGame::StaticClass()));
	if (EmptyName)
	{
		EmptyName->AccountName = TEXT("   ");
		EmptyName->bRememberAccount = true;
		LXJOfflineSave::MigrateSettings(*EmptyName);
		TestFalse(TEXT("empty account clears the remember flag"), EmptyName->bRememberAccount);
		TestTrue(TEXT("blank account trimmed to empty"), EmptyName->AccountName.IsEmpty());
	}

	ULXJSettingsSaveGame* Future = Cast<ULXJSettingsSaveGame>(
		UGameplayStatics::CreateSaveGameObject(ULXJSettingsSaveGame::StaticClass()));
	if (Future)
	{
		Future->Version = ULXJSettingsSaveGame::CurrentVersion + 1;
		Future->AccountName = TEXT("x");
		TestEqual(TEXT("future settings refused"), static_cast<int32>(LXJOfflineSave::MigrateSettings(*Future)), static_cast<int32>(LXJOfflineSave::EStatus::FutureVersion));
		TestEqual(TEXT("future settings version untouched"), Future->Version, ULXJSettingsSaveGame::CurrentVersion + 1);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJOfflineSaveRosterSlotTest, "LingXuJie.OfflineSave.RosterRoundTripAndBackup",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJOfflineSaveRosterSlotTest::RunTest(const FString& Parameters)
{
	const FString Slot = TEXT("LXJTestRoster721");
	const FString BackupSlot = TEXT("LXJTestRosterBackup721");
	RemoveSaveTestFile(SaveTestSlotPath(Slot));
	RemoveSaveTestFile(SaveTestSlotPath(BackupSlot));

	TArray<FLXJCharacterDef> Out;
	int32 OutSelected = -99;
	TestEqual(TEXT("missing slot reports NotFound"), static_cast<int32>(LXJOfflineSave::LoadRosterFromSlots(Slot, BackupSlot, Out, OutSelected)), static_cast<int32>(LXJOfflineSave::EStatus::NotFound));

	TArray<FLXJCharacterDef> RosterA;
	RosterA.Add(MakeSaveTestCharacter(TEXT("Alpha"), 5));
	RosterA.Add(MakeSaveTestCharacter(TEXT("Beta"), 12));
	TestEqual(TEXT("save roster A ok"), static_cast<int32>(LXJOfflineSave::SaveRosterToSlots(Slot, BackupSlot, RosterA, 1)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));

	TestEqual(TEXT("load roster A ok"), static_cast<int32>(LXJOfflineSave::LoadRosterFromSlots(Slot, BackupSlot, Out, OutSelected)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));
	TestEqual(TEXT("roster A count"), Out.Num(), 2);
	TestEqual(TEXT("roster A selected"), OutSelected, 1);
	TestEqual(TEXT("roster A name"), Out[0].Name, FString(TEXT("Alpha")));
	TestEqual(TEXT("roster A level"), Out[1].Level, 12);

	TArray<FLXJCharacterDef> RosterB;
	RosterB.Add(MakeSaveTestCharacter(TEXT("Gamma"), 7));
	TestEqual(TEXT("save roster B ok"), static_cast<int32>(LXJOfflineSave::SaveRosterToSlots(Slot, BackupSlot, RosterB, 0)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));
	TestTrue(TEXT("backup slot written before overwrite"), IFileManager::Get().FileExists(*SaveTestSlotPath(BackupSlot)));
	TestEqual(TEXT("load roster B ok"), static_cast<int32>(LXJOfflineSave::LoadRosterFromSlots(Slot, BackupSlot, Out, OutSelected)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));
	TestEqual(TEXT("roster B name"), Out.Num() == 1 ? Out[0].Name : FString(), FString(TEXT("Gamma")));

	// Corrupt the main slot: the backup (roster A) must be recovered and rewritten into the main slot.
	const bool bCorruptWritten = FFileHelper::SaveStringToFile(TEXT("not a save game"), *SaveTestSlotPath(Slot),
		FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	TestTrue(TEXT("corrupt main slot written"), bCorruptWritten);
	TestEqual(TEXT("corrupt main slot falls back to backup"), static_cast<int32>(LXJOfflineSave::LoadRosterFromSlots(Slot, BackupSlot, Out, OutSelected)), static_cast<int32>(LXJOfflineSave::EStatus::RecoveredFromBackup));
	TestEqual(TEXT("recovered roster A count"), Out.Num(), 2);
	TestEqual(TEXT("recovered roster A name"), Out.Num() > 0 ? Out[0].Name : FString(), FString(TEXT("Alpha")));
	TestEqual(TEXT("recovered selected"), OutSelected, 1);
	TestEqual(TEXT("main slot rewritten after recovery"), static_cast<int32>(LXJOfflineSave::LoadRosterFromSlots(Slot, BackupSlot, Out, OutSelected)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));

	// Corrupt main with no usable backup: Corrupt.
	RemoveSaveTestFile(SaveTestSlotPath(BackupSlot));
	FFileHelper::SaveStringToFile(TEXT("garbage"), *SaveTestSlotPath(Slot), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	TestEqual(TEXT("corrupt main with no backup reports Corrupt"), static_cast<int32>(LXJOfflineSave::LoadRosterFromSlots(Slot, BackupSlot, Out, OutSelected)), static_cast<int32>(LXJOfflineSave::EStatus::Corrupt));

	// Future version in the main slot: refused, not overwritten.
	ULXJSaveGame* Future = Cast<ULXJSaveGame>(UGameplayStatics::CreateSaveGameObject(ULXJSaveGame::StaticClass()));
	if (Future)
	{
		Future->Version = ULXJSaveGame::CurrentVersion + 1;
		Future->Characters.Add(MakeSaveTestCharacter(TEXT("Future"), 1));
		UGameplayStatics::SaveGameToSlot(Future, Slot, 0);
		TestEqual(TEXT("future roster slot refused"), static_cast<int32>(LXJOfflineSave::LoadRosterFromSlots(Slot, BackupSlot, Out, OutSelected)), static_cast<int32>(LXJOfflineSave::EStatus::FutureVersion));
		TestEqual(TEXT("future roster slot leaves no characters"), Out.Num(), 0);
	}

	// Legacy v0 roster on disk: migrated, rewritten, and the old copy goes to the backup slot.
	RemoveSaveTestFile(SaveTestSlotPath(Slot));
	RemoveSaveTestFile(SaveTestSlotPath(BackupSlot));
	ULXJSaveGame* Legacy = Cast<ULXJSaveGame>(UGameplayStatics::CreateSaveGameObject(ULXJSaveGame::StaticClass()));
	if (Legacy)
	{
		Legacy->Version = 0;
		Legacy->Characters.Add(MakeSaveTestCharacter(TEXT("Old"), 999));
		Legacy->SelectedIndex = 0;
		UGameplayStatics::SaveGameToSlot(Legacy, Slot, 0);
		TestEqual(TEXT("legacy v0 roster on disk migrates"), static_cast<int32>(LXJOfflineSave::LoadRosterFromSlots(Slot, BackupSlot, Out, OutSelected)), static_cast<int32>(LXJOfflineSave::EStatus::Migrated));
		TestEqual(TEXT("migrated level clamped"), Out.Num() == 1 ? Out[0].Level : -1, 60);
		TestEqual(TEXT("migrated main slot reloads as Ok"), static_cast<int32>(LXJOfflineSave::LoadRosterFromSlots(Slot, BackupSlot, Out, OutSelected)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));
		TestTrue(TEXT("legacy main copied to backup"), IFileManager::Get().FileExists(*SaveTestSlotPath(BackupSlot)));
	}

	RemoveSaveTestFile(SaveTestSlotPath(Slot));
	RemoveSaveTestFile(SaveTestSlotPath(BackupSlot));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJOfflineSaveSettingsSlotTest, "LingXuJie.OfflineSave.SettingsRoundTripAndLegacyMigrate",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJOfflineSaveSettingsSlotTest::RunTest(const FString& Parameters)
{
	const FString Slot = TEXT("LXJTestSettings721");
	const FString LegacyPath = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("LXJTestLegacyAccount721.txt"));
	RemoveSaveTestFile(SaveTestSlotPath(Slot));
	RemoveSaveTestFile(LegacyPath);

	FString Account;
	bool bRemember = true;
	TestEqual(TEXT("missing settings reports NotFound"), static_cast<int32>(LXJOfflineSave::LoadSettingsFromSlot(Slot, LegacyPath, Account, bRemember)), static_cast<int32>(LXJOfflineSave::EStatus::NotFound));
	TestTrue(TEXT("missing settings account empty"), Account.IsEmpty());
	TestFalse(TEXT("missing settings remember false"), bRemember);

	TestEqual(TEXT("save settings ok"), static_cast<int32>(LXJOfflineSave::SaveSettingsToSlot(Slot, TEXT("  acc-alpha  "), true)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));
	TestEqual(TEXT("load settings ok"), static_cast<int32>(LXJOfflineSave::LoadSettingsFromSlot(Slot, LegacyPath, Account, bRemember)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));
	TestEqual(TEXT("settings account trimmed on save"), Account, FString(TEXT("acc-alpha")));
	TestTrue(TEXT("settings remember true"), bRemember);

	// Legacy LXJ-561 text file is migrated once, then deleted.
	RemoveSaveTestFile(SaveTestSlotPath(Slot));
	const bool bLegacyWritten = FFileHelper::SaveStringToFile(TEXT("  legacy_user \r\n"), *LegacyPath,
		FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	TestTrue(TEXT("legacy text file written"), bLegacyWritten);
	TestEqual(TEXT("legacy text migrates to settings"), static_cast<int32>(LXJOfflineSave::LoadSettingsFromSlot(Slot, LegacyPath, Account, bRemember)), static_cast<int32>(LXJOfflineSave::EStatus::Migrated));
	TestEqual(TEXT("legacy account migrated"), Account, FString(TEXT("legacy_user")));
	TestTrue(TEXT("legacy account remembered"), bRemember);
	TestFalse(TEXT("legacy text file removed after migration"), IFileManager::Get().FileExists(*LegacyPath));
	TestTrue(TEXT("settings slot written by migration"), IFileManager::Get().FileExists(*SaveTestSlotPath(Slot)));
	TestEqual(TEXT("migrated settings reload as Ok"), static_cast<int32>(LXJOfflineSave::LoadSettingsFromSlot(Slot, LegacyPath, Account, bRemember)), static_cast<int32>(LXJOfflineSave::EStatus::Ok));

	// Unchecking 保存账号 clears the settings slot.
	TestTrue(TEXT("clear settings removes something"), LXJOfflineSave::ClearSettingsSlot(Slot, LegacyPath));
	TestFalse(TEXT("settings slot removed"), IFileManager::Get().FileExists(*SaveTestSlotPath(Slot)));
	TestEqual(TEXT("cleared settings report NotFound"), static_cast<int32>(LXJOfflineSave::LoadSettingsFromSlot(Slot, LegacyPath, Account, bRemember)), static_cast<int32>(LXJOfflineSave::EStatus::NotFound));

	// Future settings version is refused.
	ULXJSettingsSaveGame* Future = Cast<ULXJSettingsSaveGame>(
		UGameplayStatics::CreateSaveGameObject(ULXJSettingsSaveGame::StaticClass()));
	if (Future)
	{
		Future->Version = ULXJSettingsSaveGame::CurrentVersion + 1;
		Future->AccountName = TEXT("x");
		UGameplayStatics::SaveGameToSlot(Future, Slot, 0);
		TestEqual(TEXT("future settings slot refused"), static_cast<int32>(LXJOfflineSave::LoadSettingsFromSlot(Slot, LegacyPath, Account, bRemember)), static_cast<int32>(LXJOfflineSave::EStatus::FutureVersion));
	}

	RemoveSaveTestFile(SaveTestSlotPath(Slot));
	RemoveSaveTestFile(LegacyPath);
	return true;
}

#endif
