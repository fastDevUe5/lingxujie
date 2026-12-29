#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJUserCommandList.h"
#include "LXJUserCommandListTable.h"
#include "Engine/DataTable.h"

// LXJ-652: the imported DataTable asset is the contract.
// UserCommandList.bin: 3 rows (ActionNumber 1..3) x (UserAction simplified-Chinese label).
// Row name = decimal ActionNumber. Column names are candidate labels, not interpreted.

namespace
{
	struct Lxj652UserCommandAnchor
	{
		int32 ActionNumber;
		const TCHAR* UserAction;
	};

	const Lxj652UserCommandAnchor Lxj652UserCommandAnchors[] = {
		{ 1, TEXT("门派狩猎") },
		{ 2, TEXT("门派资料") },
		{ 3, TEXT("队伍资料") },
	};
}

// LXJ-652: UserCommandList table -> DT_UserCommandList (3 rows x 3 CSV columns).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ652UserCommandListTableTest,
	"LingXuJie.UserCommandList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ652UserCommandListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_UserCommandList.DT_UserCommandList"));
	if (!TestNotNull(TEXT("user command list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 3 client UserCommandList rows are present"),
		Table->GetRowMap().Num(), 3);

	for (const Lxj652UserCommandAnchor& Anchor : Lxj652UserCommandAnchors)
	{
		const FString RowName = FString::FromInt(Anchor.ActionNumber);
		const FLXJUserCommandListRow* Row = Table->FindRow<FLXJUserCommandListRow>(
			FName(*RowName), TEXT("LXJ652UserCommandListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.ActionNumber), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d ActionNumber"), Anchor.ActionNumber),
			Row->ActionNumber, Anchor.ActionNumber);
		TestTrue(*FString::Printf(TEXT("row %d UserAction verbatim"), Anchor.ActionNumber),
			Row->UserAction.Equals(FString(Anchor.UserAction), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("row 0 is absent"), Table->FindRow<FLXJUserCommandListRow>(
		FName(TEXT("0")), TEXT("LXJ652UserCommandListTableTest"), false));
	TestNull(TEXT("row 4 is absent"), Table->FindRow<FLXJUserCommandListRow>(
		FName(TEXT("4")), TEXT("LXJ652UserCommandListTableTest"), false));
	return true;
}

// LXJ-652: the UserCommandList reader returns the same 3 rows in ascending ActionNumber order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ652UserCommandListReaderTest,
	"LingXuJie.UserCommandList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ652UserCommandListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJUserCommandListDef>& All = LXJUserCommandLists::All();
	if (!TestEqual(TEXT("reader returns all 3 client rows"), All.Num(), 3))
	{
		return false;
	}
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		const int32 ExpectedAction = Index + 1;
		TestEqual(*FString::Printf(TEXT("row %d ActionNumber"), Index),
			All[Index].ActionNumber, ExpectedAction);
		const FLXJUserCommandListDef* Found =
			LXJUserCommandLists::FindByActionNumber(ExpectedAction);
		if (TestNotNull(*FString::Printf(TEXT("FindByActionNumber(%d)"), ExpectedAction), Found))
		{
			TestEqual(*FString::Printf(TEXT("FindByActionNumber(%d) ActionNumber"), ExpectedAction),
				Found->ActionNumber, ExpectedAction);
			TestTrue(*FString::Printf(TEXT("FindByActionNumber(%d) UserAction matches All"), ExpectedAction),
				Found->UserAction.Equals(All[Index].UserAction, ESearchCase::CaseSensitive));
		}
	}
	for (const Lxj652UserCommandAnchor& Anchor : Lxj652UserCommandAnchors)
	{
		const FLXJUserCommandListDef* Found =
			LXJUserCommandLists::FindByActionNumber(Anchor.ActionNumber);
		if (!TestNotNull(*FString::Printf(TEXT("FindByActionNumber(%d)"), Anchor.ActionNumber), Found))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("FindByActionNumber(%d) UserAction verbatim"), Anchor.ActionNumber),
			Found->UserAction.Equals(FString(Anchor.UserAction), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("ActionNumber 0 is not a row"), LXJUserCommandLists::FindByActionNumber(0));
	TestNull(TEXT("ActionNumber 4 is not a row"), LXJUserCommandLists::FindByActionNumber(4));
	TestNull(TEXT("ActionNumber -1 is not a row"), LXJUserCommandLists::FindByActionNumber(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
