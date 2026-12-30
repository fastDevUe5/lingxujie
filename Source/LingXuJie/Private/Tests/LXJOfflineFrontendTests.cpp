#include "Misc/AutomationTest.h"
#include "LXJOfflineFrontend.h"

#if WITH_DEV_AUTOMATION_TESTS

// LXJ-718 (P3-01): tests for the offline front-end state machine (LXJOfflineFrontend.h/.cpp).
// The machine is an offline adaptation (see the header); these tests prove the transition table and the
// guard/rejection semantics, not the original client's scripting or network behaviour.

namespace
{
	FLXJOfflineFrontendFacts LXJ718Facts(bool bHasCharacter, bool bHasSelectedCharacter, bool bRosterHasSpace, bool bSlotOccupied)
	{
		FLXJOfflineFrontendFacts Facts;
		Facts.bHasCharacter = bHasCharacter;
		Facts.bHasSelectedCharacter = bHasSelectedCharacter;
		Facts.bRosterHasSpace = bRosterHasSpace;
		Facts.bSlotOccupied = bSlotOccupied;
		return Facts;
	}

	bool LXJ718Step(ELXJOfflineFrontendState& State, ELXJOfflineFrontendEvent Event, const FLXJOfflineFrontendFacts& Facts,
		ELXJOfflineFrontendState ExpectedTo, ELXJOfflineFrontendRule ExpectedRule)
	{
		FLXJOfflineFrontendEvaluation Evaluation;
		const bool bAccepted = EvaluateLXJOfflineFrontend(State, Event, Facts, Evaluation);
		const bool bOk = bAccepted && Evaluation.bAccepted && Evaluation.From == State && Evaluation.To == ExpectedTo
			&& Evaluation.Rule == ExpectedRule && Evaluation.RejectionReason.IsEmpty();
		if (bAccepted)
		{
			State = Evaluation.To;
		}
		return bOk;
	}

	bool LXJ718Rejected(ELXJOfflineFrontendState State, ELXJOfflineFrontendEvent Event, const FLXJOfflineFrontendFacts& Facts, const TCHAR* ExpectedReason)
	{
		FLXJOfflineFrontendEvaluation Evaluation;
		const bool bAccepted = EvaluateLXJOfflineFrontend(State, Event, Facts, Evaluation);
		// Declaration order in the struct: bool, From, To, Guard, Rule, Reason -- construct explicitly to stay readable.
		return !bAccepted && !Evaluation.bAccepted && Evaluation.From == State && Evaluation.To == State
			&& Evaluation.RejectionReason == FString(ExpectedReason);
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJOfflineFrontendTableTest, "LingXuJie.OfflineFrontend.TransitionTable",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJOfflineFrontendTableTest::RunTest(const FString& Parameters)
{
	const TArrayView<const FLXJOfflineFrontendTransition> Table = LXJOfflineFrontendTransitions();
	TestEqual(TEXT("24 transitions"), Table.Num(), 24);

	// (from, event, guard) must be unique; the same (from, event) may carry two guarded rows
	// (SecondPasswordConfirmed: NoCharacter -> CharacterCreation, HasCharacter -> CharacterSelect),
	// evaluated in table order with the first holding guard winning.
	TSet<TPair<TPair<ELXJOfflineFrontendState, ELXJOfflineFrontendEvent>, ELXJOfflineFrontendGuard>> Rows;
	int32 EntryCount = 0;
	int32 StayCount = 0;
	int32 TravelCount = 0;
	TSet<ELXJOfflineFrontendState> Sources;
	for (const FLXJOfflineFrontendTransition& Transition : Table)
	{
		TestTrue(TEXT("event in range"), Transition.Event != ELXJOfflineFrontendEvent::Count && static_cast<uint8>(Transition.Event) < static_cast<uint8>(ELXJOfflineFrontendEvent::Count));
		TestTrue(TEXT("from in range"), Transition.From != ELXJOfflineFrontendState::Count && static_cast<uint8>(Transition.From) < static_cast<uint8>(ELXJOfflineFrontendState::Count));
		TestTrue(TEXT("to in range"), Transition.To != ELXJOfflineFrontendState::Count && static_cast<uint8>(Transition.To) < static_cast<uint8>(ELXJOfflineFrontendState::Count));
		TestTrue(TEXT("guard in range"), Transition.Guard != ELXJOfflineFrontendGuard::Count && static_cast<uint8>(Transition.Guard) < static_cast<uint8>(ELXJOfflineFrontendGuard::Count));
		const TPair<ELXJOfflineFrontendState, ELXJOfflineFrontendEvent> Key(Transition.From, Transition.Event);
		const TPair<TPair<ELXJOfflineFrontendState, ELXJOfflineFrontendEvent>, ELXJOfflineFrontendGuard> Row(Key, Transition.Guard);
		TestFalse(TEXT("unique (from, event, guard) row"), Rows.Contains(Row));
		Rows.Add(Row);
		Sources.Add(Transition.From);
		TestTrue(TEXT("rule in range"), Transition.Rule == ELXJOfflineFrontendRule::Entry || Transition.Rule == ELXJOfflineFrontendRule::Stay || Transition.Rule == ELXJOfflineFrontendRule::Travel);
		switch (Transition.Rule)
		{
		case ELXJOfflineFrontendRule::Entry:
			++EntryCount;
			TestTrue(TEXT("Entry only leaves Boot"), Transition.From == ELXJOfflineFrontendState::Boot);
			break;
		case ELXJOfflineFrontendRule::Stay:
			++StayCount;
			TestTrue(TEXT("Stay keeps the state"), Transition.To == Transition.From);
			break;
		case ELXJOfflineFrontendRule::Travel:
			++TravelCount;
			TestNotEqual(TEXT("Travel changes the state"), Transition.To, Transition.From);
			break;
		}
	}
	TestEqual(TEXT("4 entry transitions"), EntryCount, 4);
	TestEqual(TEXT("10 stay transitions"), StayCount, 10);
	TestEqual(TEXT("10 travel transitions"), TravelCount, 10);
	TestEqual(TEXT("every state is a source"), Sources.Num(), 7);
	// Every state is reachable from Boot.
	TArray<ELXJOfflineFrontendState> Reached;
	Reached.Add(ELXJOfflineFrontendState::Boot);
	for (int32 Pass = 0; Pass < 8; ++Pass)
	{
		for (const FLXJOfflineFrontendTransition& Transition : Table)
		{
			if (Reached.Contains(Transition.From) && !Reached.Contains(Transition.To))
			{
				Reached.Add(Transition.To);
			}
		}
	}
	TestEqual(TEXT("all 7 states reachable from Boot"), Reached.Num(), 7);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJOfflineFrontendFirstRunTest, "LingXuJie.OfflineFrontend.FirstRunPath",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJOfflineFrontendFirstRunTest::RunTest(const FString& Parameters)
{
	ELXJOfflineFrontendState State = ELXJOfflineFrontendState::Boot;
	const FLXJOfflineFrontendFacts NoCharacter = LXJ718Facts(false, false, true, false);
	const FLXJOfflineFrontendFacts HasSelected = LXJ718Facts(true, true, true, true);
	const FLXJOfflineFrontendFacts FullRoster = LXJ718Facts(true, true, false, true);

	TestTrue(TEXT("boot -> server list"), LXJ718Step(State, ELXJOfflineFrontendEvent::LoginSceneReady, NoCharacter, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendRule::Entry));
	TestTrue(TEXT("server row selected stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::ServerSelected, NoCharacter, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendRule::Stay));
	TestTrue(TEXT("server connect -> login dialog"), LXJ718Step(State, ELXJOfflineFrontendEvent::ServerConnectRequested, NoCharacter, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("login -> second password"), LXJ718Step(State, ELXJOfflineFrontendEvent::LoginSubmitted, NoCharacter, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("second password close -> login dialog"), LXJ718Step(State, ELXJOfflineFrontendEvent::SecondPasswordClosed, NoCharacter, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("login again -> second password"), LXJ718Step(State, ELXJOfflineFrontendEvent::LoginSubmitted, NoCharacter, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("second password confirm (no character) -> creation"), LXJ718Step(State, ELXJOfflineFrontendEvent::SecondPasswordConfirmed, NoCharacter, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("creation scene ready stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::CharMakeSceneReady, NoCharacter, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendRule::Stay));
	TestTrue(TEXT("creation cancel returns to select"), LXJ718Step(State, ELXJOfflineFrontendEvent::CreationCancelled, NoCharacter, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("select -> create again"), LXJ718Step(State, ELXJOfflineFrontendEvent::CreateRequested, NoCharacter, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("character committed -> select"), LXJ718Step(State, ELXJOfflineFrontendEvent::CharacterCommitted, NoCharacter, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("select scene ready stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::SelectSceneReady, NoCharacter, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Stay));
	TestTrue(TEXT("slot selected stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::CharacterSelected, HasSelected, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Stay));
	TestTrue(TEXT("delete confirm requested stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::DeleteRequested, HasSelected, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Stay));
	TestTrue(TEXT("delete confirmed stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::DeleteConfirmed, HasSelected, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Stay));
	TestTrue(TEXT("world enter -> world"), LXJ718Step(State, ELXJOfflineFrontendEvent::WorldEnterRequested, HasSelected, ELXJOfflineFrontendState::World, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("world scene ready stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::WorldSceneReady, HasSelected, ELXJOfflineFrontendState::World, ELXJOfflineFrontendRule::Stay));
	TestEqual(TEXT("ends in World"), State, ELXJOfflineFrontendState::World);
	// The full roster keeps the select state but refuses creating another character.
	TestTrue(TEXT("full roster refuses create"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendEvent::CreateRequested, FullRoster, TEXT("guard_failed")));
	TestTrue(TEXT("full roster refuses commit"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendEvent::CharacterCommitted, FullRoster, TEXT("guard_failed")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJOfflineFrontendReturnTest, "LingXuJie.OfflineFrontend.ReturnWithCharacterPath",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJOfflineFrontendReturnTest::RunTest(const FString& Parameters)
{
	ELXJOfflineFrontendState State = ELXJOfflineFrontendState::Boot;
	const FLXJOfflineFrontendFacts HasCharacter = LXJ718Facts(true, true, true, true);

	TestTrue(TEXT("boot -> server list"), LXJ718Step(State, ELXJOfflineFrontendEvent::LoginSceneReady, HasCharacter, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendRule::Entry));
	TestTrue(TEXT("connect -> login dialog"), LXJ718Step(State, ELXJOfflineFrontendEvent::ServerConnectRequested, HasCharacter, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("login -> second password"), LXJ718Step(State, ELXJOfflineFrontendEvent::LoginSubmitted, HasCharacter, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("second password confirm (has character) -> select"), LXJ718Step(State, ELXJOfflineFrontendEvent::SecondPasswordConfirmed, HasCharacter, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("select -> create (roster has space)"), LXJ718Step(State, ELXJOfflineFrontendEvent::CreateRequested, HasCharacter, ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("creation commit -> select"), LXJ718Step(State, ELXJOfflineFrontendEvent::CharacterCommitted, HasCharacter, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("logout -> server list"), LXJ718Step(State, ELXJOfflineFrontendEvent::LogoutRequested, HasCharacter, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("re-entered login scene stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::LoginSceneReady, HasCharacter, ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendRule::Stay));
	TestTrue(TEXT("connect again -> login dialog"), LXJ718Step(State, ELXJOfflineFrontendEvent::ServerConnectRequested, HasCharacter, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("re-entered login scene in dialog stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::LoginSceneReady, HasCharacter, ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendRule::Stay));
	TestTrue(TEXT("login again -> second password"), LXJ718Step(State, ELXJOfflineFrontendEvent::LoginSubmitted, HasCharacter, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("second password scene ready stays"), LXJ718Step(State, ELXJOfflineFrontendEvent::LoginSceneReady, HasCharacter, ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendRule::Stay));
	TestTrue(TEXT("confirm -> select"), LXJ718Step(State, ELXJOfflineFrontendEvent::SecondPasswordConfirmed, HasCharacter, ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendRule::Travel));
	TestTrue(TEXT("enter world"), LXJ718Step(State, ELXJOfflineFrontendEvent::WorldEnterRequested, HasCharacter, ELXJOfflineFrontendState::World, ELXJOfflineFrontendRule::Travel));
	TestEqual(TEXT("ends in World"), State, ELXJOfflineFrontendState::World);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJOfflineFrontendRejectTest, "LingXuJie.OfflineFrontend.GuardsAndRejections",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJOfflineFrontendRejectTest::RunTest(const FString& Parameters)
{
	const FLXJOfflineFrontendFacts Empty = LXJ718Facts(false, false, true, false);
	const FLXJOfflineFrontendFacts HasSelected = LXJ718Facts(true, true, true, true);
	const FLXJOfflineFrontendFacts NoSelection = LXJ718Facts(true, false, true, false);

	// Guard failures: state is unchanged and the reason is guard_failed.
	TestTrue(TEXT("slot not occupied"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendEvent::CharacterSelected, Empty, TEXT("guard_failed")));
	TestTrue(TEXT("delete request needs selection"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendEvent::DeleteRequested, NoSelection, TEXT("guard_failed")));
	TestTrue(TEXT("delete confirm needs selection"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendEvent::DeleteConfirmed, NoSelection, TEXT("guard_failed")));
	TestTrue(TEXT("enter world needs selection"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendEvent::WorldEnterRequested, NoSelection, TEXT("guard_failed")));
	TestTrue(TEXT("creation cancel needs nothing"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendEvent::CreationCancelled, HasSelected, TEXT("no_transition")));

	// Events that do not belong to the state: no_transition.
	TestTrue(TEXT("boot: server connect rejected"), LXJ718Rejected(ELXJOfflineFrontendState::Boot, ELXJOfflineFrontendEvent::ServerConnectRequested, HasSelected, TEXT("no_transition")));
	TestTrue(TEXT("boot: login submitted rejected"), LXJ718Rejected(ELXJOfflineFrontendState::Boot, ELXJOfflineFrontendEvent::LoginSubmitted, HasSelected, TEXT("no_transition")));
	TestTrue(TEXT("server list: create rejected"), LXJ718Rejected(ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendEvent::CreateRequested, HasSelected, TEXT("no_transition")));
	TestTrue(TEXT("login dialog: second password confirm rejected"), LXJ718Rejected(ELXJOfflineFrontendState::LoginDialog, ELXJOfflineFrontendEvent::SecondPasswordConfirmed, Empty, TEXT("no_transition")));
	TestTrue(TEXT("second password: login submitted rejected"), LXJ718Rejected(ELXJOfflineFrontendState::SecondPassword, ELXJOfflineFrontendEvent::LoginSubmitted, HasSelected, TEXT("no_transition")));
	TestTrue(TEXT("creation: enter world rejected"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterCreation, ELXJOfflineFrontendEvent::WorldEnterRequested, HasSelected, TEXT("no_transition")));
	TestTrue(TEXT("select: login submitted rejected"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendEvent::LoginSubmitted, HasSelected, TEXT("no_transition")));
	TestTrue(TEXT("select: cancel rejected"), LXJ718Rejected(ELXJOfflineFrontendState::CharacterSelect, ELXJOfflineFrontendEvent::CreationCancelled, HasSelected, TEXT("no_transition")));
	TestTrue(TEXT("world: logout rejected"), LXJ718Rejected(ELXJOfflineFrontendState::World, ELXJOfflineFrontendEvent::LogoutRequested, HasSelected, TEXT("no_transition")));
	TestTrue(TEXT("world: enter world rejected"), LXJ718Rejected(ELXJOfflineFrontendState::World, ELXJOfflineFrontendEvent::WorldEnterRequested, HasSelected, TEXT("no_transition")));

	// Out-of-range event / state never mutates anything.
	TestTrue(TEXT("unknown event rejected"), LXJ718Rejected(ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendEvent::Count, HasSelected, TEXT("no_transition")));
	TestTrue(TEXT("unknown state rejected"), LXJ718Rejected(ELXJOfflineFrontendState::Count, ELXJOfflineFrontendEvent::LoginSceneReady, HasSelected, TEXT("no_transition")));

	// The evaluation's default-constructed fields are overwritten from the current state.
	FLXJOfflineFrontendEvaluation Evaluation;
	const bool bAccepted = EvaluateLXJOfflineFrontend(ELXJOfflineFrontendState::ServerList, ELXJOfflineFrontendEvent::ServerSelected, HasSelected, Evaluation);
	TestTrue(TEXT("accepted"), bAccepted);
	TestEqual(TEXT("from"), Evaluation.From, ELXJOfflineFrontendState::ServerList);
	TestEqual(TEXT("to"), Evaluation.To, ELXJOfflineFrontendState::ServerList);
	TestEqual(TEXT("guard"), Evaluation.Guard, ELXJOfflineFrontendGuard::None);
	TestEqual(TEXT("rule"), Evaluation.Rule, ELXJOfflineFrontendRule::Stay);
	TestTrue(TEXT("no rejection reason"), Evaluation.RejectionReason.IsEmpty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJOfflineFrontendNamesTest, "LingXuJie.OfflineFrontend.NamesAndGuards",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJOfflineFrontendNamesTest::RunTest(const FString& Parameters)
{
	for (uint8 i = 0; i < static_cast<uint8>(ELXJOfflineFrontendState::Count); ++i)
	{
		const ELXJOfflineFrontendState State = static_cast<ELXJOfflineFrontendState>(i);
		TestNotEqual(TEXT("state name known"), FString(LXJOfflineFrontendStateName(State)), FString(TEXT("Unknown")));
	}
	for (uint8 i = 0; i < static_cast<uint8>(ELXJOfflineFrontendEvent::Count); ++i)
	{
		const ELXJOfflineFrontendEvent Event = static_cast<ELXJOfflineFrontendEvent>(i);
		TestNotEqual(TEXT("event name known"), FString(LXJOfflineFrontendEventName(Event)), FString(TEXT("Unknown")));
	}
	for (uint8 i = 0; i < static_cast<uint8>(ELXJOfflineFrontendGuard::Count); ++i)
	{
		const ELXJOfflineFrontendGuard Guard = static_cast<ELXJOfflineFrontendGuard>(i);
		TestNotEqual(TEXT("guard name known"), FString(LXJOfflineFrontendGuardName(Guard)), FString(TEXT("Unknown")));
	}
	TestEqual(TEXT("entry rule name"), FString(LXJOfflineFrontendRuleName(ELXJOfflineFrontendRule::Entry)), FString(TEXT("Entry")));
	TestEqual(TEXT("stay rule name"), FString(LXJOfflineFrontendRuleName(ELXJOfflineFrontendRule::Stay)), FString(TEXT("Stay")));
	TestEqual(TEXT("travel rule name"), FString(LXJOfflineFrontendRuleName(ELXJOfflineFrontendRule::Travel)), FString(TEXT("Travel")));
	TestEqual(TEXT("unknown state"), FString(LXJOfflineFrontendStateName(ELXJOfflineFrontendState::Count)), FString(TEXT("Unknown")));
	TestEqual(TEXT("unknown event"), FString(LXJOfflineFrontendEventName(ELXJOfflineFrontendEvent::Count)), FString(TEXT("Unknown")));
	TestEqual(TEXT("unknown guard"), FString(LXJOfflineFrontendGuardName(ELXJOfflineFrontendGuard::Count)), FString(TEXT("Unknown")));

	const FLXJOfflineFrontendFacts Empty = LXJ718Facts(false, false, true, false);
	const FLXJOfflineFrontendFacts Full = LXJ718Facts(true, true, false, true);
	TestTrue(TEXT("None always holds"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::None, Empty));
	TestTrue(TEXT("NoCharacter holds when empty"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::NoCharacter, Empty));
	TestFalse(TEXT("NoCharacter fails when character exists"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::NoCharacter, Full));
	TestTrue(TEXT("HasCharacter holds when character exists"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::HasCharacter, Full));
	TestFalse(TEXT("HasCharacter fails when empty"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::HasCharacter, Empty));
	TestTrue(TEXT("RosterHasSpace holds when empty"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::RosterHasSpace, Empty));
	TestFalse(TEXT("RosterHasSpace fails when full"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::RosterHasSpace, Full));
	TestTrue(TEXT("SlotOccupied holds when occupied"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::SlotOccupied, Full));
	TestFalse(TEXT("SlotOccupied fails when empty"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::SlotOccupied, Empty));
	TestTrue(TEXT("HasSelectedCharacter holds when selected"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::HasSelectedCharacter, Full));
	TestFalse(TEXT("HasSelectedCharacter fails when not selected"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::HasSelectedCharacter, Empty));
	// Out-of-range guards never hold.
	TestFalse(TEXT("unknown guard fails"), LXJOfflineFrontendGuardHolds(ELXJOfflineFrontendGuard::Count, Full));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
