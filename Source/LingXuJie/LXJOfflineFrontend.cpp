#include "LXJOfflineFrontend.h"

namespace
{
	// LXJ-718: the offline front-end transition table. One entry per line so the audit
	// (Tools/original_import/p3_frontend.py) can parse it and compare it with the plan/ledger.
	// Rule: Entry = first arrival from Boot; Stay = same state; Travel = state change.
	const FLXJOfflineFrontendTransition GLXJOfflineFrontendTransitions[] =
	{
		{ ELXJOfflineFrontendEvent::LoginSceneReady, ELXJOfflineFrontendState::Boot, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendRule::Entry },
		{ ELXJOfflineFrontendEvent::CharMakeSceneReady, ELXJOfflineFrontendState::Boot, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendRule::Entry },
		{ ELXJOfflineFrontendEvent::SelectSceneReady, ELXJOfflineFrontendState::Boot, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Entry },
		{ ELXJOfflineFrontendEvent::WorldSceneReady, ELXJOfflineFrontendState::Boot, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::World, ELXJOfflineFrontendRule::Entry },
		{ ELXJOfflineFrontendEvent::ServerSelected, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::ServerConnectRequested, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendRule::Travel },
		{ ELXJOfflineFrontendEvent::LoginSceneReady, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::LoginSubmitted, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendRule::Travel },
		{ ELXJOfflineFrontendEvent::LoginSceneReady, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::SecondPasswordClosed, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendRule::Travel },
		{ ELXJOfflineFrontendEvent::SecondPasswordConfirmed, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendGuard::NoCharacter, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendRule::Travel },
		{ ELXJOfflineFrontendEvent::SecondPasswordConfirmed, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendGuard::HasCharacter, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Travel },
		{ ELXJOfflineFrontendEvent::LoginSceneReady, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::CharMakeSceneReady, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::CharacterCommitted, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendGuard::RosterHasSpace, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Travel },
		{ ELXJOfflineFrontendEvent::CreationCancelled, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::SelectSceneReady, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::CharacterSelected, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendGuard::SlotOccupied, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::CreateRequested, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendGuard::RosterHasSpace, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendRule::Travel },
		{ ELXJOfflineFrontendEvent::DeleteRequested, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendGuard::HasSelectedCharacter, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::DeleteConfirmed, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendGuard::HasSelectedCharacter, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Stay },
		{ ELXJOfflineFrontendEvent::WorldEnterRequested, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendGuard::HasSelectedCharacter, ELXJOfflineFrontendState::World, ELXJOfflineFrontendRule::Travel },
		{ ELXJOfflineFrontendEvent::LogoutRequested, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendRule::Travel },
		{ ELXJOfflineFrontendEvent::WorldSceneReady, ELXJOfflineFrontendState::World, ELXJOfflineFrontendGuard::None, ELXJOfflineFrontendState::World, ELXJOfflineFrontendRule::Stay },
	};
}

TArrayView<const FLXJOfflineFrontendTransition> LXJOfflineFrontendTransitions()
{
	return MakeArrayView(GLXJOfflineFrontendTransitions, UE_ARRAY_COUNT(GLXJOfflineFrontendTransitions));
}

const TCHAR* LXJOfflineFrontendStateName(ELXJOfflineFrontendState State)
{
	switch (State)
	{
	case ELXJOfflineFrontendState::Boot: return TEXT("Boot");
	case ELXJOfflineFrontendState::ServerList: return TEXT("ServerList");
	case ELXJOfflineFrontendState::LoginDialog: return TEXT("LoginDialog");
	case ELXJOfflineFrontendState::SecondPassword: return TEXT("SecondPassword");
	case ELXJOfflineFrontendState::CharacterCreation: return TEXT("CharacterCreation");
	case ELXJOfflineFrontendState::CharacterSelect: return TEXT("CharacterSelect");
	case ELXJOfflineFrontendState::World: return TEXT("World");
	default: return TEXT("Unknown");
	}
}

const TCHAR* LXJOfflineFrontendEventName(ELXJOfflineFrontendEvent Event)
{
	switch (Event)
	{
	case ELXJOfflineFrontendEvent::LoginSceneReady: return TEXT("LoginSceneReady");
	case ELXJOfflineFrontendEvent::CharMakeSceneReady: return TEXT("CharMakeSceneReady");
	case ELXJOfflineFrontendEvent::SelectSceneReady: return TEXT("SelectSceneReady");
	case ELXJOfflineFrontendEvent::WorldSceneReady: return TEXT("WorldSceneReady");
	case ELXJOfflineFrontendEvent::ServerSelected: return TEXT("ServerSelected");
	case ELXJOfflineFrontendEvent::ServerConnectRequested: return TEXT("ServerConnectRequested");
	case ELXJOfflineFrontendEvent::LoginSubmitted: return TEXT("LoginSubmitted");
	case ELXJOfflineFrontendEvent::SecondPasswordClosed: return TEXT("SecondPasswordClosed");
	case ELXJOfflineFrontendEvent::SecondPasswordConfirmed: return TEXT("SecondPasswordConfirmed");
	case ELXJOfflineFrontendEvent::CreateRequested: return TEXT("CreateRequested");
	case ELXJOfflineFrontendEvent::CharacterCommitted: return TEXT("CharacterCommitted");
	case ELXJOfflineFrontendEvent::CreationCancelled: return TEXT("CreationCancelled");
	case ELXJOfflineFrontendEvent::CharacterSelected: return TEXT("CharacterSelected");
	case ELXJOfflineFrontendEvent::DeleteRequested: return TEXT("DeleteRequested");
	case ELXJOfflineFrontendEvent::DeleteConfirmed: return TEXT("DeleteConfirmed");
	case ELXJOfflineFrontendEvent::WorldEnterRequested: return TEXT("WorldEnterRequested");
	case ELXJOfflineFrontendEvent::LogoutRequested: return TEXT("LogoutRequested");
	default: return TEXT("Unknown");
	}
}

const TCHAR* LXJOfflineFrontendGuardName(ELXJOfflineFrontendGuard Guard)
{
	switch (Guard)
	{
	case ELXJOfflineFrontendGuard::None: return TEXT("None");
	case ELXJOfflineFrontendGuard::NoCharacter: return TEXT("NoCharacter");
	case ELXJOfflineFrontendGuard::HasCharacter: return TEXT("HasCharacter");
	case ELXJOfflineFrontendGuard::RosterHasSpace: return TEXT("RosterHasSpace");
	case ELXJOfflineFrontendGuard::SlotOccupied: return TEXT("SlotOccupied");
	case ELXJOfflineFrontendGuard::HasSelectedCharacter: return TEXT("HasSelectedCharacter");
	default: return TEXT("Unknown");
	}
}

const TCHAR* LXJOfflineFrontendRuleName(ELXJOfflineFrontendRule Rule)
{
	switch (Rule)
	{
	case ELXJOfflineFrontendRule::Entry: return TEXT("Entry");
	case ELXJOfflineFrontendRule::Stay: return TEXT("Stay");
	case ELXJOfflineFrontendRule::Travel: return TEXT("Travel");
	default: return TEXT("Unknown");
	}
}

bool LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard Guard, const FLXJOfflineFrontendFacts& Facts)
{
	switch (Guard)
	{
	case ELXJOfflineFrontendGuard::None: return true;
	case ELXJOfflineFrontendGuard::NoCharacter: return !Facts.bHasCharacter;
	case ELXJOfflineFrontendGuard::HasCharacter: return Facts.bHasCharacter;
	case ELXJOfflineFrontendGuard::RosterHasSpace: return Facts.bRosterHasSpace;
	case ELXJOfflineFrontendGuard::SlotOccupied: return Facts.bSlotOccupied;
	case ELXJOfflineFrontendGuard::HasSelectedCharacter: return Facts.bHasSelectedCharacter;
	default: return false;
	}
}

bool EvaluateLXJOfflineFrontend(
	ELXJOfflineFrontendState Current,
	ELXJOfflineFrontendEvent Event,
	const FLXJOfflineFrontendFacts& Facts,
	FLXJOfflineFrontendEvaluation& OutEvaluation)
{
	OutEvaluation = FLXJOfflineFrontendEvaluation();
	OutEvaluation.From = Current;
	OutEvaluation.To = Current;

	bool bMatchedEventAndState = false;
	for (const FLXJOfflineFrontendTransition& Transition : LXJOfflineFrontendTransitions())
	{
		if (Transition.From != Current || Transition.Event != Event)
		{
			continue;
		}
		bMatchedEventAndState = true;
		if (!LXJOfflineFrontendGuardHolds(Transition.Guard, Facts))
		{
			continue;
		}
		OutEvaluation.bAccepted = true;
		OutEvaluation.To = Transition.To;
		OutEvaluation.Guard = Transition.Guard;
		OutEvaluation.Rule = Transition.Rule;
		OutEvaluation.RejectionReason.Reset();
		return true;
	}
	OutEvaluation.bAccepted = false;
	OutEvaluation.To = Current;
	OutEvaluation.RejectionReason = bMatchedEventAndState ? FString(TEXT("guard_failed")) : FString(TEXT("no_transition"));
	return false;
}
