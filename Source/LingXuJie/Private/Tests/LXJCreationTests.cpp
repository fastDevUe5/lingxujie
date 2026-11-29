#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJCreation.h"

// The creation screen's cursor rule and its data table are checked here rather than by watching the
// viewport. Docs/CREATION-UI.md asks for three index tests: wrapping at both ends, a single-option
// part that cannot be stepped past, and a zero-count list that must not divide by zero. The fourth
// test pins the JSON -> C++ path the screen depends on, because a table that fails to load shows up
// as an empty screen and nothing else.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCreationStepWrapTest, "LingXuJie.Creation.StepWrapsAtBothEnds",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCreationStepWrapTest::RunTest(const FString& Parameters)
{
	// Six options: Up from the first goes to the last, Down from the last goes to the first.
	TestEqual(TEXT("up from the first wraps to the last"), LXJCreation::StepIndex(0, -1, 6), 5);
	TestEqual(TEXT("down from the last wraps to the first"), LXJCreation::StepIndex(5, 1, 6), 0);

	// Ordinary moves stay ordinary.
	TestEqual(TEXT("three to the right"), LXJCreation::StepIndex(2, 3, 6), 5);
	TestEqual(TEXT("three to the left"), LXJCreation::StepIndex(2, -3, 6), 5);
	TestEqual(TEXT("zero delta stays put"), LXJCreation::StepIndex(3, 0, 6), 3);

	// A stale index from a shorter list is normalised instead of trusted.
	TestEqual(TEXT("out-of-range current is wrapped"), LXJCreation::StepIndex(99, 0, 6), 3);
	TestEqual(TEXT("negative current is wrapped"), LXJCreation::StepIndex(-1, 0, 6), 5);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCreationSingleOptionTest, "LingXuJie.Creation.SingleOptionStaysPut",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCreationSingleOptionTest::RunTest(const FString& Parameters)
{
	// A part with exactly one model must not be steppable past it, in either direction, repeatedly.
	for (int32 Delta = -3; Delta <= 3; ++Delta)
	{
		TestEqual(FString::Printf(TEXT("delta %d on a one-option part"), Delta),
			LXJCreation::StepIndex(0, Delta, 1), 0);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCreationEmptyTest, "LingXuJie.Creation.EmptyListIsSafe",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCreationEmptyTest::RunTest(const FString& Parameters)
{
	// No options at all is a data problem (creation_data.py --check reports it); the screen must not
	// crash or index into an empty array on the way to saying so.
	TestEqual(TEXT("zero count, positive delta"), LXJCreation::StepIndex(0, 1, 0), 0);
	TestEqual(TEXT("zero count, negative delta"), LXJCreation::StepIndex(3, -2, 0), 0);
	TestEqual(TEXT("negative count"), LXJCreation::StepIndex(1, 1, -4), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCreationTableTest, "LingXuJie.Creation.TableMatchesGeneratedData",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCreationTableTest::RunTest(const FString& Parameters)
{
	FLXJCreationModel Model;
	const bool bLoaded = Model.Load();
	if (!TestTrue(FString::Printf(TEXT("generated table expands (%s)"), *Model.LoadError), bLoaded))
	{
		return false;
	}

	// man.chx declares these five parts; the screen's row order is the client's order.
	TestEqual(TEXT("five categories"), Model.Table.Categories.Num(), 5);
	TestEqual(TEXT("as many choices as categories"), Model.Choices.Num(), Model.Table.Categories.Num());
	const TCHAR* ExpectedKeys[] = { TEXT("body"), TEXT("hair"), TEXT("face"), TEXT("hand"), TEXT("shoes") };
	for (int32 Index = 0; Index < 5 && Model.Table.Categories.IsValidIndex(Index); ++Index)
	{
		const FLXJCreationCategory& Category = Model.Table.Categories[Index];
		TestEqual(FString::Printf(TEXT("category %d key"), Index), Category.Key, FString(ExpectedKeys[Index]));
		TestTrue(FString::Printf(TEXT("%s has options"), *Category.Key), Category.Options.Num() > 0);
		TestTrue(FString::Printf(TEXT("%s default is in range"), *Category.Key),
			Category.Options.IsValidIndex(Category.Default));
		TestTrue(FString::Printf(TEXT("%s starts on its default"), *Category.Key),
			Model.Choices.IsValidIndex(Index) && Model.Choices[Index] == Category.Default);
	}

	// The log line the acceptance check greps: five `key=value` pairs, space separated.
	TArray<FString> Parts;
	Model.DescribeSelection().ParseIntoArray(Parts, TEXT(" "), true);
	TestEqual(TEXT("selection line has one part per category"), Parts.Num(), Model.Table.Categories.Num());
	for (const FString& Part : Parts)
	{
		TestTrue(FString::Printf(TEXT("'%s' is key=value"), *Part), Part.Contains(TEXT("=")));
	}

	// Esc restores the defaults, so a cancelled screen never keeps a half-made character.
	const FString Defaults = Model.DescribeSelection();
	Model.StepChoice(1);
	Model.Cancel();
	TestEqual(TEXT("cancel restores the defaults"), Model.DescribeSelection(), Defaults);
	TestEqual(TEXT("cancel leaves the screen cancelled"), static_cast<int32>(Model.State),
		static_cast<int32>(ELXJCreationState::Cancelled));

	// Enter records the state; the log line comes from the same DescribeSelection above.
	Model.Confirm();
	TestEqual(TEXT("confirm leaves the screen confirmed"), static_cast<int32>(Model.State),
		static_cast<int32>(ELXJCreationState::Confirmed));
	return true;
}

#endif
