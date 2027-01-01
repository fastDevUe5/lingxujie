#include "LXJFlowSubsystem.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "LXJOfflineSave.h"
#include "LXJSaveGame.h"

// LogTemp matches the rest of the project's [LingXuJie] lines, which log_scan reads. A macro rather than a
// helper: FString::Printf takes varargs, not a va_list, so a forwarding function would not compile.
#define FLOW_LOG(Format, ...) \
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] FLOW: " Format), ##__VA_ARGS__)

ULXJFlowSubsystem* ULXJFlowSubsystem::Get(const UObject* WorldContextObject)
{
	if (!WorldContextObject)
	{
		return nullptr;
	}
	UGameInstance* GameInstance = UGameplayStatics::GetGameInstance(WorldContextObject);
	return GameInstance ? GameInstance->GetSubsystem<ULXJFlowSubsystem>() : nullptr;
}

void ULXJFlowSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	// The default is what the client's CharMake_SelectOption table calls the first option: 侠士 / 啡色短发1 / 鹰眼1 / 剑.
	const FLXJCharacterDef Defaults;
	FLOW_LOG(TEXT("subsystem ready (defaults: %s)"), *Defaults.ToLogString());
	Characters.Reset();
	SelectedCharacterIndex = INDEX_NONE;
	RosterRevision = 0;
	FrontendState = ELXJOfflineFrontendState::Boot;
	FrontendRevision = 0;
	LoadRoster();
}

void ULXJFlowSubsystem::Deinitialize()
{
	FLOW_LOG(TEXT("subsystem released"));
	Super::Deinitialize();
}

void ULXJFlowSubsystem::LoadRoster()
{
	// LXJ-721 (P4-01): versioned local roster save with v0 -> v1 migration and backup-slot fallback.
	const LXJOfflineSave::EStatus Status = LXJOfflineSave::LoadRoster(Characters, SelectedCharacterIndex);
	const TCHAR* StatusText = LXJOfflineSave::StatusName(Status);
	FLOW_LOG(TEXT("OFFLINE_SAVE: roster load status=%s slot=%s count=%d selected=%d"),
		StatusText, *LXJOfflineSave::RosterSlotName(), Characters.Num(), SelectedCharacterIndex);
	switch (Status)
	{
	case LXJOfflineSave::EStatus::NotFound:
		FLOW_LOG(TEXT("roster empty (no save slot %s)"), *LXJOfflineSave::RosterSlotName());
		break;
	case LXJOfflineSave::EStatus::Migrated:
		FLOW_LOG(TEXT("OFFLINE_SAVE: roster migrated to version %d and rewritten (backup slot %s)"),
			ULXJSaveGame::CurrentVersion, *LXJOfflineSave::RosterBackupSlotName());
		break;
	case LXJOfflineSave::EStatus::RecoveredFromBackup:
		FLOW_LOG(TEXT("OFFLINE_SAVE: roster recovered from backup slot %s after main slot %s was unreadable"),
			*LXJOfflineSave::RosterBackupSlotName(), *LXJOfflineSave::RosterSlotName());
		break;
	case LXJOfflineSave::EStatus::FutureVersion:
		FLOW_LOG(TEXT("OFFLINE_SAVE: roster refused: stored version is newer than this build (current=%d)"),
			ULXJSaveGame::CurrentVersion);
		break;
	case LXJOfflineSave::EStatus::Corrupt:
		FLOW_LOG(TEXT("OFFLINE_SAVE: roster load failed: main slot %s unreadable and no usable backup"),
			*LXJOfflineSave::RosterSlotName());
		break;
	case LXJOfflineSave::EStatus::SaveFailed:
		FLOW_LOG(TEXT("OFFLINE_SAVE: roster migration could not be rewritten to slot %s"),
			*LXJOfflineSave::RosterSlotName());
		break;
	case LXJOfflineSave::EStatus::Ok:
	default:
		break;
	}
	if (Characters.Num() > MaxCharacterSlots)
	{
		FLOW_LOG(TEXT("roster loaded %d entries; clamped to %d"), Characters.Num(), MaxCharacterSlots);
		Characters.SetNum(MaxCharacterSlots);
	}
	if (Characters.Num() > 0)
	{
		++RosterRevision;
	}
	FLOW_LOG(TEXT("roster loaded: count=%d selected=%d"), Characters.Num(), SelectedCharacterIndex);
}

bool ULXJFlowSubsystem::SaveRoster()
{
	const LXJOfflineSave::EStatus Status = LXJOfflineSave::SaveRoster(Characters, SelectedCharacterIndex);
	const bool bSaved = Status == LXJOfflineSave::EStatus::Ok;
	if (bSaved)
	{
		FLOW_LOG(TEXT("OFFLINE_SAVE: roster save status=ok version=%d count=%d selected=%d slot=%s backup_slot=%s"),
			ULXJSaveGame::CurrentVersion, Characters.Num(), SelectedCharacterIndex,
			*LXJOfflineSave::RosterSlotName(), *LXJOfflineSave::RosterBackupSlotName());
		FLOW_LOG(TEXT("roster save ok: count=%d selected=%d slot=%s"),
			Characters.Num(), SelectedCharacterIndex, *LXJOfflineSave::RosterSlotName());
	}
	else
	{
		FLOW_LOG(TEXT("OFFLINE_SAVE: roster save status=%s count=%d selected=%d slot=%s"),
			LXJOfflineSave::StatusName(Status), Characters.Num(), SelectedCharacterIndex,
			*LXJOfflineSave::RosterSlotName());
		FLOW_LOG(TEXT("roster save FAILED: count=%d selected=%d slot=%s"),
			Characters.Num(), SelectedCharacterIndex, *LXJOfflineSave::RosterSlotName());
	}
	return bSaved;
}

const FLXJCharacterDef& ULXJFlowSubsystem::GetCharacterDef() const
{
	static const FLXJCharacterDef EmptyDefinition;
	return Characters.IsValidIndex(SelectedCharacterIndex) ? Characters[SelectedCharacterIndex] : EmptyDefinition;
}

bool ULXJFlowSubsystem::HasCharacterDef() const
{
	return Characters.IsValidIndex(SelectedCharacterIndex);
}

const FLXJCharacterDef* ULXJFlowSubsystem::GetCharacterAt(int32 Index) const
{
	return Characters.IsValidIndex(Index) ? &Characters[Index] : nullptr;
}

int32 ULXJFlowSubsystem::FindRosterIndexAtStandpoint(int32 Standpoint) const
{
	if (Standpoint < 0 || Standpoint >= MaxCharacterSlots)
	{
		return INDEX_NONE;
	}
	for (int32 Index = 0; Index < Characters.Num(); ++Index)
	{
		if (static_cast<int32>(Characters[Index].Standpoint) == Standpoint)
		{
			return Index;
		}
	}
	return INDEX_NONE;
}

const FLXJCharacterDef* ULXJFlowSubsystem::GetCharacterAtStandpoint(int32 Standpoint) const
{
	const int32 Index = FindRosterIndexAtStandpoint(Standpoint);
	return Characters.IsValidIndex(Index) ? &Characters[Index] : nullptr;
}

bool ULXJFlowSubsystem::SelectCharacter(int32 Index)
{
	if (!AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::CharacterSelected, MakeOfflineFrontendFacts(Characters.IsValidIndex(Index)), TEXT("SelectCharacter")))
	{
		FLOW_LOG(TEXT("character select ignored: slot %d is empty or the offline front-end refused it"), Index);
		return false;
	}
	if (!Characters.IsValidIndex(Index))
	{
		FLOW_LOG(TEXT("character select ignored: slot %d is empty"), Index);
		return false;
	}
	if (SelectedCharacterIndex == Index)
	{
		FLOW_LOG(TEXT("character select unchanged: slot %d name=%s"), Index, *Characters[Index].Name);
		return true;
	}
	SelectedCharacterIndex = Index;
	++RosterRevision;
	FLOW_LOG(TEXT("character selected: slot=%d name=%s"), Index, *Characters[Index].Name);
	SaveRoster();
	return true;
}

bool ULXJFlowSubsystem::DeleteSelectedCharacter()
{
	if (!AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::DeleteConfirmed, MakeOfflineFrontendFacts(false), TEXT("DeleteSelectedCharacter")))
	{
		FLOW_LOG(TEXT("character delete ignored: no selected character or the offline front-end refused it"));
		return false;
	}
	if (!Characters.IsValidIndex(SelectedCharacterIndex))
	{
		FLOW_LOG(TEXT("character delete ignored: no selected character"));
		return false;
	}
	const int32 RemovedIndex = SelectedCharacterIndex;
	const FString RemovedName = Characters[RemovedIndex].Name;
	Characters.RemoveAt(RemovedIndex);
	if (Characters.Num() == 0)
	{
		SelectedCharacterIndex = INDEX_NONE;
	}
	else if (SelectedCharacterIndex >= Characters.Num())
	{
		SelectedCharacterIndex = Characters.Num() - 1;
	}
	++RosterRevision;
	FLOW_LOG(TEXT("character deleted: slot=%d name=%s remaining=%d selected=%d"),
		RemovedIndex, *RemovedName, Characters.Num(), SelectedCharacterIndex);
	SaveRoster();
	return true;
}

bool ULXJFlowSubsystem::SetSelectedCharacterLevel(int32 NewLevel)
{
	if (!Characters.IsValidIndex(SelectedCharacterIndex))
	{
		FLOW_LOG(TEXT("character level sync ignored: no selected character (requested level=%d)"), NewLevel);
		return false;
	}
	FLXJCharacterDef& Definition = Characters[SelectedCharacterIndex];
	const int32 TargetLevel = FMath::Clamp(NewLevel, 1, FLXJCharacterDef::MaxLevel);
	if (Definition.Level == TargetLevel)
	{
		return true;
	}
	const int32 OldLevel = Definition.Level;
	Definition.Level = TargetLevel;
	++RosterRevision;
	FLOW_LOG(TEXT("character level synced: slot=%d name=%s level=%d old=%d"),
		SelectedCharacterIndex, *Definition.Name, TargetLevel, OldLevel);
	return SaveRoster();
}

void ULXJFlowSubsystem::TravelTo(FName MapName)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		FLOW_LOG(TEXT("no world; cannot travel to %s"), *MapName.ToString());
		return;
	}
	FLOW_LOG(TEXT("travel -> %s (has character = %s)"), *MapName.ToString(),
		HasCharacterDef() ? TEXT("yes") : TEXT("no"));
	UGameplayStatics::OpenLevel(World, MapName);
}

FLXJOfflineFrontendFacts ULXJFlowSubsystem::MakeOfflineFrontendFacts(bool bSlotOccupied) const
{
	FLXJOfflineFrontendFacts Facts;
	Facts.bHasCharacter = Characters.Num() > 0;
	Facts.bHasSelectedCharacter = Characters.IsValidIndex(SelectedCharacterIndex);
	Facts.bRosterHasSpace = Characters.Num() < MaxCharacterSlots;
	Facts.bSlotOccupied = bSlotOccupied;
	return Facts;
}

bool ULXJFlowSubsystem::AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent Event, const FLXJOfflineFrontendFacts& Facts, const TCHAR* Caller)
{
	const ELXJOfflineFrontendState From = FrontendState;
	FLXJOfflineFrontendEvaluation Evaluation;
	const bool bAccepted = EvaluateLXJOfflineFrontend(From, Event, Facts, Evaluation);
	if (!bAccepted)
	{
		FLOW_LOG(TEXT("FRONTEND: state=%s event=%s -> %s rejected reason=%s caller=%s revision=%d"),
			LXJOfflineFrontendStateName(From), LXJOfflineFrontendEventName(Event),
			LXJOfflineFrontendStateName(FrontendState), *Evaluation.RejectionReason, Caller, FrontendRevision);
		return false;
	}
	FrontendState = Evaluation.To;
	++FrontendRevision;
	FLOW_LOG(TEXT("FRONTEND: state=%s event=%s -> %s accepted rule=%s guard=%s evidence=offline_adaptation caller=%s revision=%d"),
		LXJOfflineFrontendStateName(From), LXJOfflineFrontendEventName(Event),
		LXJOfflineFrontendStateName(FrontendState), LXJOfflineFrontendRuleName(Evaluation.Rule),
		LXJOfflineFrontendGuardName(Evaluation.Guard), Caller, FrontendRevision);
	return true;
}

bool ULXJFlowSubsystem::NotifyOfflineFrontend(ELXJOfflineFrontendEvent Event, const TCHAR* Caller)
{
	return AcceptOfflineFrontendEvent(Event, MakeOfflineFrontendFacts(false), Caller);
}

void ULXJFlowSubsystem::BeginLogin()
{
	if (!AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::LogoutRequested, MakeOfflineFrontendFacts(false), TEXT("BeginLogin")))
	{
		return;
	}
	TravelTo(LoginMap());
}

void ULXJFlowSubsystem::StartCharMake()
{
	if (!AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::CreateRequested, MakeOfflineFrontendFacts(false), TEXT("StartCharMake")))
	{
		return;
	}
	TravelTo(CharMakeMap());
}

bool ULXJFlowSubsystem::CancelCharMake()
{
	// LXJ-724: owner ruling 2026-12-30 - creation cancel closes the dialog directly (the original
	// CMID_CharCancel); the CreationCancelled transition travels CharacterCreation -> CharacterSelect.
	if (!AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::CreationCancelled, MakeOfflineFrontendFacts(false), TEXT("CancelCharMake")))
	{
		return false;
	}
	TravelTo(SelectMap());
	return true;
}

void ULXJFlowSubsystem::ContinueAfterLogin()
{
	if (!AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::SecondPasswordConfirmed, MakeOfflineFrontendFacts(false), TEXT("ContinueAfterLogin")))
	{
		return;
	}
	if (Characters.Num() > 0)
	{
		if (!Characters.IsValidIndex(SelectedCharacterIndex))
		{
			SelectedCharacterIndex = 0;
		}
		FLOW_LOG(TEXT("post-login: %d roster character(s) -> character select"), Characters.Num());
		TravelTo(SelectMap());
		return;
	}
	FLOW_LOG(TEXT("post-login: empty roster -> character creation"));
	TravelTo(CharMakeMap());
}

bool ULXJFlowSubsystem::CommitCharacter(const FLXJCharacterDef& Definition)
{
	if (!AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::CharacterCommitted, MakeOfflineFrontendFacts(false), TEXT("CommitCharacter")))
	{
		FLOW_LOG(TEXT("character commit rejected: offline front-end refused the event (roster %d/%d)"), Characters.Num(), MaxCharacterSlots);
		return false;
	}
	if (Characters.Num() >= MaxCharacterSlots)
	{
		FLOW_LOG(TEXT("character commit rejected: roster full (%d/%d)"), Characters.Num(), MaxCharacterSlots);
		return false;
	}
	FLXJCharacterDef StoredDefinition = Definition;
	StoredDefinition.Level = StoredDefinition.ClampedLevel();
	// LXJ-782: the new character takes the first free standpoint slot 0..4 (reference server
	// StandingArrayNum[i] assigns each character a standpoint; the list row equals that slot, so a
	// deleted character leaves its row blank and its seat empty instead of shifting the others).
	int32 FreeStandpoint = INDEX_NONE;
	for (int32 Slot = 0; Slot < MaxCharacterSlots && FreeStandpoint == INDEX_NONE; ++Slot)
	{
		if (FindRosterIndexAtStandpoint(Slot) == INDEX_NONE)
		{
			FreeStandpoint = Slot;
		}
	}
	if (FreeStandpoint == INDEX_NONE)
	{
		FLOW_LOG(TEXT("character commit rejected: no free standpoint slot (%d/%d)"), Characters.Num(), MaxCharacterSlots);
		return false;
	}
	StoredDefinition.Standpoint = static_cast<uint8>(FreeStandpoint);
	Characters.Add(StoredDefinition);
	SelectedCharacterIndex = Characters.Num() - 1;
	++RosterRevision;
	FLOW_LOG(TEXT("character committed: %s standpoint=%d (roster slot=%d count=%d)"),
		*StoredDefinition.ToLogString(), FreeStandpoint, SelectedCharacterIndex, Characters.Num());
	SaveRoster();
	TravelTo(SelectMap());
	return true;
}

bool ULXJFlowSubsystem::EnterWorld()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		FLOW_LOG(TEXT("no world; cannot enter the game world"));
		return false;
	}
	if (!AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::WorldEnterRequested, MakeOfflineFrontendFacts(false), TEXT("EnterWorld")))
	{
		return false;
	}
	FLOW_LOG(TEXT("enter world with %s: %s"),
		HasCharacterDef() ? TEXT("selected character") : TEXT("defaults (no selected character)"),
		*GetCharacterDef().ToLogString());
	UGameplayStatics::OpenLevel(World, WorldMap());
	return true;
}
