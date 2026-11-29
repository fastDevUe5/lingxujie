#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJCharacter.h"

// The clip choice is a pure function so it can be pinned down here instead of by watching the viewport.
// Thresholds come from the character: 30 cm/s counts as standing, sprint or faster than 1.15x the walk
// speed counts as running, and a swing in progress always wins.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJAnimStateStandTest, "LingXuJie.AnimState.Standing",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJAnimStateStandTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("still"), LXJChooseAnimState(0.f, false, 0.f, 520.f), ELXJAnimState::Stand);
	TestEqual(TEXT("creeping below the threshold"), LXJChooseAnimState(25.f, false, 0.f, 520.f),
		ELXJAnimState::Stand);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJAnimStateWalkRunTest, "LingXuJie.AnimState.WalkAndRun",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJAnimStateWalkRunTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("walking speed"), LXJChooseAnimState(520.f, false, 0.f, 520.f), ELXJAnimState::Walk);
	TestEqual(TEXT("sprint key held"), LXJChooseAnimState(520.f, true, 0.f, 520.f), ELXJAnimState::Run);
	TestEqual(TEXT("faster than a walk"), LXJChooseAnimState(700.f, false, 0.f, 520.f), ELXJAnimState::Run);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJAnimStateSwordTest, "LingXuJie.AnimState.SwordWinsWhileSwinging",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJAnimStateSwordTest::RunTest(const FString& Parameters)
{
	// A swing is committed: it keeps playing even while running, because the client's attack animations
	// include the step and cancelling them mid-frame is what makes a character look like it is sliding.
	TestEqual(TEXT("swinging while still"), LXJChooseAnimState(0.f, false, 0.4f, 520.f),
		ELXJAnimState::Sword);
	TestEqual(TEXT("swinging while running"), LXJChooseAnimState(880.f, true, 0.4f, 520.f),
		ELXJAnimState::Sword);
	TestEqual(TEXT("swing over, back to running"), LXJChooseAnimState(880.f, true, 0.f, 520.f),
		ELXJAnimState::Run);
	return true;
}

#endif
