#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJChxList.h"
#include "LXJChxListTable.h"
#include "LXJTitanBreakList.h"
#include "LXJTitanBreakListTable.h"
#include "Engine/DataTable.h"

// LXJ-649: the imported DataTable assets are the contract. ItemChxList.bin has 2 .chx filename
// tokens (declared count '2' on line 1); NpcChxList.bin has 87 (declared count '87'). Titan
// BreakList.bin is a single integer line, 100. Row name = decimal 0-based EntryIndex. Column
// names are candidate labels, not interpreted.

namespace
{
	const TCHAR* Lxj649ExpectedChxFileName(int32 KindIndex, int32 EntryIndex)
	{
		if (KindIndex == 0)
		{
			switch (EntryIndex)
			{
			case 0: return TEXT("item_saleA.chx");
			case 1: return TEXT("item_saleB.chx");
			default: return nullptr;
			}
		}
		switch (EntryIndex)
		{
		case 0: return TEXT("null.chx");
		case 75: return TEXT("n_dark.chx");
		case 80: return TEXT("titan_npc.chx");
		default: break;
		}
		if (EntryIndex >= 1 && EntryIndex <= 86)
		{
			// N001..N086 except the irregular names handled above.
			static FString Buffer;
			Buffer = FString::Printf(TEXT("N%03d.chx"), EntryIndex);
			return *Buffer;
		}
		return nullptr;
	}

	bool Lxj649CheckChxListTable(
		FAutomationTestBase& Test,
		const TCHAR* TablePath,
		const TCHAR* Label,
		int32 KindIndex,
		int32 EntryCount,
		int32 LengthMin,
		int32 LengthMax)
	{
		UDataTable* Table = LoadObject<UDataTable>(nullptr, TablePath);
		if (!Test.TestNotNull(*FString::Printf(TEXT("%s loads"), Label), Table))
		{
			return false;
		}
		Test.TestEqual(*FString::Printf(TEXT("%s row count"), Label),
			Table->GetRowMap().Num(), EntryCount);

		for (int32 Index = 0; Index < EntryCount; ++Index)
		{
			const FString RowName = FString::FromInt(Index);
			const FLXJChxListRow* Row = Table->FindRow<FLXJChxListRow>(
				FName(*RowName), TEXT("LXJChxListTableTest"), false);
			if (Test.TestNotNull(
				*FString::Printf(TEXT("%s row %d exists"), Label, Index), Row))
			{
				const TCHAR* Expected = Lxj649ExpectedChxFileName(KindIndex, Index);
				Test.TestEqual(*FString::Printf(TEXT("%s row %d EntryIndex"), Label, Index),
					Row->EntryIndex, Index);
				Test.TestTrue(*FString::Printf(TEXT("%s row %d FileName verbatim '%s'"),
					Label, Index, Expected ? Expected : TEXT("?")),
					Expected && Row->FileName.Equals(FString(Expected), ESearchCase::CaseSensitive));
				Test.TestTrue(*FString::Printf(TEXT("%s row %d FileName ends with .chx"), Label, Index),
					Row->FileName.EndsWith(TEXT(".chx"), ESearchCase::CaseSensitive));
			}
		}

		int32 BadRowNames = 0;
		int32 MinIndex = MAX_int32;
		int32 MaxIndex = MIN_int32;
		int32 LengthMinSeen = MAX_int32;
		int32 LengthMaxSeen = MIN_int32;
		int32 BadExtension = 0;
		TSet<int32> Indices;
		TArray<FString> DistinctFiles;
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJChxListRow* Row = Table->FindRow<FLXJChxListRow>(
				Pair.Key, TEXT("LXJChxListTableTest"), false);
			if (!Row)
			{
				continue;
			}
			const FString ExpectedName = FString::FromInt(Row->EntryIndex);
			if (!Pair.Key.ToString().Equals(ExpectedName, ESearchCase::CaseSensitive))
			{
				++BadRowNames;
			}
			Indices.Add(Row->EntryIndex);
			MinIndex = FMath::Min(MinIndex, Row->EntryIndex);
			MaxIndex = FMath::Max(MaxIndex, Row->EntryIndex);
			LengthMinSeen = FMath::Min(LengthMinSeen, Row->FileName.Len());
			LengthMaxSeen = FMath::Max(LengthMaxSeen, Row->FileName.Len());
			if (!Row->FileName.EndsWith(TEXT(".chx"), ESearchCase::CaseSensitive))
			{
				++BadExtension;
			}
			bool bSeen = false;
			for (const FString& Seen : DistinctFiles)
			{
				if (Seen.Equals(Row->FileName, ESearchCase::CaseSensitive))
				{
					bSeen = true;
					break;
				}
			}
			if (!bSeen)
			{
				DistinctFiles.Add(Row->FileName);
			}
		}
		Test.TestEqual(*FString::Printf(TEXT("%s row names equal decimal EntryIndex"), Label), BadRowNames, 0);
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex distinct count"), Label), Indices.Num(), EntryCount);
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex minimum"), Label), MinIndex, 0);
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex maximum"), Label), MaxIndex, EntryCount - 1);
		Test.TestEqual(*FString::Printf(TEXT("%s FileName distinct count"), Label), DistinctFiles.Num(), EntryCount);
		Test.TestEqual(*FString::Printf(TEXT("%s shortest FileName length"), Label), LengthMinSeen, LengthMin);
		Test.TestEqual(*FString::Printf(TEXT("%s longest FileName length"), Label), LengthMaxSeen, LengthMax);
		Test.TestEqual(*FString::Printf(TEXT("%s every FileName ends with .chx"), Label), BadExtension, 0);
		Test.TestNull(*FString::Printf(TEXT("%s row %d is absent"), Label, EntryCount),
			Table->FindRow<FLXJChxListRow>(FName(*FString::FromInt(EntryCount)),
				TEXT("LXJChxListTableTest"), false));
		Test.TestNull(*FString::Printf(TEXT("%s non-numeric row name is absent"), Label),
			Table->FindRow<FLXJChxListRow>(FName(TEXT("abc")),
				TEXT("LXJChxListTableTest"), false));
		return true;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJChxListTableTest, "LingXuJie.ChxList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJChxListTableTest::RunTest(const FString& Parameters)
{
	Lxj649CheckChxListTable(*this, TEXT("/Game/Data/DT_ItemChxList.DT_ItemChxList"),
		TEXT("ItemChxList"), 0, 2, 14, 14);
	Lxj649CheckChxListTable(*this, TEXT("/Game/Data/DT_NpcChxList.DT_NpcChxList"),
		TEXT("NpcChxList"), 1, 87, 8, 13);
	return true;
}

// LXJ-649: the read-only reader returns the same contract in ascending EntryIndex order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJChxListReaderTest, "LingXuJie.ChxList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

namespace
{
	bool Lxj649CheckChxListReader(
		FAutomationTestBase& Test,
		ELXJChxListKind Kind,
		int32 KindIndex,
		const TCHAR* Label,
		int32 EntryCount)
	{
		const TArray<FLXJChxListDef>& All = LXJChxLists::All(Kind);
		if (!Test.TestEqual(*FString::Printf(TEXT("%s reader returns all %d client rows"), Label, EntryCount),
			All.Num(), EntryCount))
		{
			return false;
		}
		for (int32 Index = 0; Index < All.Num(); ++Index)
		{
			const TCHAR* Expected = Lxj649ExpectedChxFileName(KindIndex, Index);
			Test.TestEqual(*FString::Printf(TEXT("%s row %d EntryIndex"), Label, Index),
				All[Index].EntryIndex, Index);
			Test.TestTrue(*FString::Printf(TEXT("%s row %d FileName verbatim"), Label, Index),
				Expected != nullptr && All[Index].FileName.Equals(FString(Expected), ESearchCase::CaseSensitive));
			const FLXJChxListDef* Found = LXJChxLists::FindByIndex(Kind, Index);
			if (Test.TestNotNull(*FString::Printf(TEXT("%s FindByIndex(%d)"), Label, Index), Found))
			{
				Test.TestEqual(*FString::Printf(TEXT("%s FindByIndex(%d) EntryIndex"), Label, Index),
					Found->EntryIndex, Index);
				Test.TestTrue(*FString::Printf(TEXT("%s FindByIndex(%d) FileName"), Label, Index),
					Found->FileName.Equals(All[Index].FileName, ESearchCase::CaseSensitive));
			}
		}
		Test.TestNull(*FString::Printf(TEXT("%s EntryIndex -1 is not a row"), Label),
			LXJChxLists::FindByIndex(Kind, -1));
		Test.TestNull(*FString::Printf(TEXT("%s EntryIndex %d is not a row"), Label, EntryCount),
			LXJChxLists::FindByIndex(Kind, EntryCount));
		return true;
	}
}

bool FLXJChxListReaderTest::RunTest(const FString& Parameters)
{
	Lxj649CheckChxListReader(*this, ELXJChxListKind::Item, 0, TEXT("item chx list"), 2);
	Lxj649CheckChxListReader(*this, ELXJChxListKind::Npc, 1, TEXT("npc chx list"), 87);
	TestEqual(TEXT("an unknown chx-list kind returns an empty catalog"),
		LXJChxLists::All(static_cast<ELXJChxListKind>(99)).Num(), 0);
	TestNull(TEXT("an unknown chx-list kind finds no row"),
		LXJChxLists::FindByIndex(static_cast<ELXJChxListKind>(99), 0));
	return true;
}

// LXJ-649: TitanBreakList.bin -> DT_TitanBreakList (1 row x 1 source token, value 100).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanBreakListTableTest, "LingXuJie.TitanBreakList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanBreakListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_TitanBreakList.DT_TitanBreakList"));
	if (!TestNotNull(TEXT("titan break list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 1 client TitanBreakList.bin row is present"), Table->GetRowMap().Num(), 1);
	const FLXJTitanBreakListRow* Row = Table->FindRow<FLXJTitanBreakListRow>(
		FName(TEXT("0")), TEXT("LXJTitanBreakListTableTest"), false);
	if (TestNotNull(TEXT("row 0 exists"), Row))
	{
		TestEqual(TEXT("row 0 EntryIndex"), Row->EntryIndex, 0);
		TestEqual(TEXT("row 0 Value"), Row->Value, 100);
	}
	TestNull(TEXT("row 1 is absent"), Table->FindRow<FLXJTitanBreakListRow>(
		FName(TEXT("1")), TEXT("LXJTitanBreakListTableTest"), false));
	TestNull(TEXT("non-numeric row name is absent"), Table->FindRow<FLXJTitanBreakListRow>(
		FName(TEXT("abc")), TEXT("LXJTitanBreakListTableTest"), false));
	return true;
}

// LXJ-649: the read-only reader returns the same contract in ascending EntryIndex order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanBreakListReaderTest, "LingXuJie.TitanBreakList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanBreakListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJTitanBreakListDef>& All = LXJTitanBreakLists::All();
	if (!TestEqual(TEXT("reader returns all 1 client row"), All.Num(), 1))
	{
		return false;
	}
	TestEqual(TEXT("first row EntryIndex"), All[0].EntryIndex, 0);
	TestEqual(TEXT("first row Value"), All[0].Value, 100);
	const FLXJTitanBreakListDef* Found = LXJTitanBreakLists::FindByIndex(0);
	if (TestNotNull(TEXT("FindByIndex(0)"), Found))
	{
		TestEqual(TEXT("FindByIndex(0) EntryIndex"), Found->EntryIndex, 0);
		TestEqual(TEXT("FindByIndex(0) Value"), Found->Value, 100);
	}
	TestNull(TEXT("EntryIndex -1 is not a row"), LXJTitanBreakLists::FindByIndex(-1));
	TestNull(TEXT("EntryIndex 1 is not a row"), LXJTitanBreakLists::FindByIndex(1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
