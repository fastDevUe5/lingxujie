// LXJ-718 (P3-01): offline frontend state machine for the local replica.
//
// Plain C++ (no UCLASS/USTRUCT/UENUM) so adding it needs no UnrealHeaderTool reflection and no class-layout
// change. The states/events/transitions are an OFFLINE ADAPTATION of the original client's front-end
// sequence as described in Docs/plans/original-client-replica-plan.md section 7 (P3-01): no original
// scripting VM, network protocol or runtime UI dispatch is claimed (A11 remains a holdout).
//
// Evidence grade for every transition: offline_adaptation. The machine is driven only by
// ULXJFlowSubsystem (LXJFlowSubsystem.cpp) from UMG button handlers and scene-ready notifications.

#pragma once

#include "CoreMinimal.h"

/** Offline front-end states. */
enum class ELXJOfflineFrontendState : uint8
{
	Boot,
	ServerList,
	LoginDialog,
	SecondPassword,
	CharacterCreation,
	CharacterSelect,
	World,
	Count
};

/** Offline front-end events. */
enum class ELXJOfflineFrontendEvent : uint8
{
	LoginSceneReady,
	CharMakeSceneReady,
	SelectSceneReady,
	WorldSceneReady,
	ServerSelected,
	ServerConnectRequested,
	LoginSubmitted,
	SecondPasswordClosed,
	SecondPasswordConfirmed,
	CreateRequested,
	CharacterCommitted,
	CreationCancelled,
	CharacterSelected,
	DeleteRequested,
	DeleteConfirmed,
	WorldEnterRequested,
	LogoutRequested,
	Count
};

/** Guards evaluated against the offline facts of the current flow state. */
enum class ELXJOfflineFrontendGuard : uint8
{
	None,
	NoCharacter,
	HasCharacter,
	RosterHasSpace,
	SlotOccupied,
	HasSelectedCharacter,
	Count
};

/** Facts the machine can observe (derived from ULXJFlowSubsystem's local roster only). */
struct FLXJOfflineFrontendFacts
{
	bool bHasCharacter = false;
	bool bHasSelectedCharacter = false;
	bool bRosterHasSpace = true;
	bool bSlotOccupied = false;
};

/** How a matching transition acts on the state. */
enum class ELXJOfflineFrontendRule : uint8
{
	Entry,
	Stay,
	Travel
};

struct FLXJOfflineFrontendTransition
{
	ELXJOfflineFrontendEvent Event;
	ELXJOfflineFrontendState From;
	ELXJOfflineFrontendGuard Guard;
	ELXJOfflineFrontendState To;
	ELXJOfflineFrontendRule Rule;
};

struct FLXJOfflineFrontendEvaluation
{
	bool bAccepted = false;
	ELXJOfflineFrontendState From = ELXJOfflineFrontendState::Boot;
	ELXJOfflineFrontendState To = ELXJOfflineFrontendState::Boot;
	ELXJOfflineFrontendGuard Guard = ELXJOfflineFrontendGuard::None;
	ELXJOfflineFrontendRule Rule = ELXJOfflineFrontendRule::Stay;
	/** Empty when accepted; "no_transition" or "guard_failed" when rejected. */
	FString RejectionReason;
};

/** The fixed transition table (24 entries). */
TArrayView<const FLXJOfflineFrontendTransition> LXJOfflineFrontendTransitions();

const TCHAR* LXJOfflineFrontendStateName(ELXJOfflineFrontendState State);
const TCHAR* LXJOfflineFrontendEventName(ELXJOfflineFrontendEvent Event);
const TCHAR* LXJOfflineFrontendGuardName(ELXJOfflineFrontendGuard Guard);
const TCHAR* LXJOfflineFrontendRuleName(ELXJOfflineFrontendRule Rule);

bool LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard Guard, const FLXJOfflineFrontendFacts& Facts);

/**
 * Evaluate one event against the current state. Never mutates Current: an event with no matching
 * transition for (Current, Event) is rejected with "no_transition"; a matching transition whose guard
 * fails is rejected with "guard_failed".
 */
bool EvaluateLXJOfflineFrontend(
	ELXJOfflineFrontendState Current,
	ELXJOfflineFrontendEvent Event,
	const FLXJOfflineFrontendFacts& Facts,
	FLXJOfflineFrontendEvaluation& OutEvaluation);
