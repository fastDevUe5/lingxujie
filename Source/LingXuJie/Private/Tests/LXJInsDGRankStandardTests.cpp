#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJInsDGRankStandard.h"
#include "LXJInsDGRankStandardTable.h"
#include "Engine/DataTable.h"

// LXJ-631: the imported DataTable asset is the contract: the 9 client InsDGRankStandard.bin
// rows (EntryId 1..9 is the row name; Value1..Value8 are the literal tab-separated integers).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJInsDGRankStandardTableTest,
	"LingXuJie.InsDGRankStandard.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJInsDGRankStandardTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_InsDGRankStandard.DT_InsDGRankStandard"));
	if (!TestNotNull(TEXT("ins dg rank standard table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 9 client InsDGRankStandard.bin rows are present"),
		Table->GetRowMap().Num(), 9);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 EntryId;
		int32 Value1;
		int32 Value2;
		int32 Value3;
		int32 Value4;
		int32 Value5;
		int32 Value6;
		int32 Value7;
		int32 Value8;
	};
	const FAnchor Anchors[] = {
		{ TEXT("1"), 1, 720000, 780000, 900000, 1000000, 100, 90, 80, 60 },
		{ TEXT("2"), 2, 780000, 900000, 1140000, 1300000, 120, 105, 90, 65 },
		{ TEXT("3"), 3, 1860000, 1890000, 1980000, 2100000, 270, 245, 220, 190 },
		{ TEXT("4"), 4, 2100000, 2220000, 2520000, 2700000, 230, 210, 185, 150 },
		{ TEXT("5"), 5, 2400000, 2800000, 3200000, 3500000, 900, 650, 600, 500 },
		{ TEXT("6"), 6, 720000, 780000, 900000, 1000000, 100, 90, 80, 60 },
		{ TEXT("7"), 7, 720000, 780000, 900000, 1000000, 100, 90, 80, 60 },
		{ TEXT("8"), 8, 720000, 780000, 900000, 1000000, 100, 90, 80, 60 },
		{ TEXT("9"), 9, 720000, 780000, 900000, 1000000, 100, 90, 80, 60 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJInsDGRankStandardRow* Row = Table->FindRow<FLXJInsDGRankStandardRow>(
			FName(Anchor.RowName), TEXT("InsDGRankStandardTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s EntryId"), *Tag), Row->EntryId, Anchor.EntryId);
		TestEqual(*FString::Printf(TEXT("%s Value1"), *Tag), Row->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("%s Value2"), *Tag), Row->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("%s Value3"), *Tag), Row->Value3, Anchor.Value3);
		TestEqual(*FString::Printf(TEXT("%s Value4"), *Tag), Row->Value4, Anchor.Value4);
		TestEqual(*FString::Printf(TEXT("%s Value5"), *Tag), Row->Value5, Anchor.Value5);
		TestEqual(*FString::Printf(TEXT("%s Value6"), *Tag), Row->Value6, Anchor.Value6);
		TestEqual(*FString::Printf(TEXT("%s Value7"), *Tag), Row->Value7, Anchor.Value7);
		TestEqual(*FString::Printf(TEXT("%s Value8"), *Tag), Row->Value8, Anchor.Value8);
	}

	int32 BadRowNames = 0;
	int32 BadAscending = 0;
	int32 BadDescending = 0;
	TSet<int32> EntryIds;
	TSet<FString> ValueRows;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	int32 SameAsRow1Rows = 0;

	// First pass collects the value tuples so every row can be compared to row 1 afterwards.
	TMap<int32, FString> ValueRowByEntryId;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJInsDGRankStandardRow* Row = Table->FindRow<FLXJInsDGRankStandardRow>(
			Pair.Key, TEXT("InsDGRankStandardTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->EntryId))
		{
			++BadRowNames;
		}
		if (!(Row->Value1 < Row->Value2 && Row->Value2 < Row->Value3
			&& Row->Value3 < Row->Value4))
		{
			++BadAscending;
		}
		if (!(Row->Value5 > Row->Value6 && Row->Value6 > Row->Value7
			&& Row->Value7 > Row->Value8))
		{
			++BadDescending;
		}
		EntryIds.Add(Row->EntryId);
		ValueRowByEntryId.Add(Row->EntryId,
			FString::Printf(TEXT("%d|%d|%d|%d|%d|%d|%d|%d"),
				Row->Value1, Row->Value2, Row->Value3, Row->Value4,
				Row->Value5, Row->Value6, Row->Value7, Row->Value8));
		ValueRows.Add(FString::Printf(TEXT("%d|%d|%d|%d|%d|%d|%d|%d"),
			Row->Value1, Row->Value2, Row->Value3, Row->Value4,
			Row->Value5, Row->Value6, Row->Value7, Row->Value8));
		EntryIdMin = FMath::Min(EntryIdMin, Row->EntryId);
		EntryIdMax = FMath::Max(EntryIdMax, Row->EntryId);
	}
	const FString* Row1Values = ValueRowByEntryId.Find(1);
	if (TestNotNull(TEXT("row 1 exists for the equality check"), Row1Values))
	{
		for (const int32 EntryId : { 1, 6, 7, 8, 9 })
		{
			const FString* Values = ValueRowByEntryId.Find(EntryId);
			if (Values && *Values == *Row1Values)
			{
				++SameAsRow1Rows;
			}
		}
	}

	TestEqual(TEXT("row names equal the decimal EntryId on all 9 rows"), BadRowNames, 0);
	TestEqual(TEXT("EntryId has 9 distinct values"), EntryIds.Num(), 9);
	TestEqual(TEXT("EntryId minimum"), EntryIdMin, 1);
	TestEqual(TEXT("EntryId maximum"), EntryIdMax, 9);
	TestEqual(TEXT("Value1 < Value2 < Value3 < Value4 on all rows"), BadAscending, 0);
	TestEqual(TEXT("Value5 > Value6 > Value7 > Value8 on all rows"), BadDescending, 0);
	TestEqual(TEXT("only 5 distinct value rows"), ValueRows.Num(), 5);
	TestEqual(TEXT("rows 1, 6, 7, 8 and 9 share row 1's Value1..Value8"), SameAsRow1Rows, 5);

	TestEqual(TEXT("EntryId 9 exists"), Table->FindRow<FLXJInsDGRankStandardRow>(
		FName(TEXT("9")), TEXT("InsDGRankStandardTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("EntryId 10 is not a row"), Table->FindRow<FLXJInsDGRankStandardRow>(
		FName(TEXT("10")), TEXT("InsDGRankStandardTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("EntryId 0 is not a row"), Table->FindRow<FLXJInsDGRankStandardRow>(
		FName(TEXT("0")), TEXT("InsDGRankStandardTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-631: the read-only reader returns the same contract, sorted by EntryId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJInsDGRankStandardReaderTest,
	"LingXuJie.InsDGRankStandard.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJInsDGRankStandardReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJInsDGRankStandardDef>& All = LXJInsDGRankStandards::All();
	if (!TestEqual(TEXT("reader returns all 9 client rows"), All.Num(), 9))
	{
		return false;
	}
	TestEqual(TEXT("first row EntryId"), All[0].EntryId, 1);
	TestEqual(TEXT("first row Value1"), All[0].Value1, 720000);
	TestEqual(TEXT("first row Value2"), All[0].Value2, 780000);
	TestEqual(TEXT("first row Value3"), All[0].Value3, 900000);
	TestEqual(TEXT("first row Value4"), All[0].Value4, 1000000);
	TestEqual(TEXT("first row Value5"), All[0].Value5, 100);
	TestEqual(TEXT("first row Value8"), All[0].Value8, 60);
	TestEqual(TEXT("fifth row EntryId"), All[4].EntryId, 5);
	TestEqual(TEXT("fifth row Value1"), All[4].Value1, 2400000);
	TestEqual(TEXT("fifth row Value4"), All[4].Value4, 3500000);
	TestEqual(TEXT("fifth row Value5"), All[4].Value5, 900);
	TestEqual(TEXT("fifth row Value8"), All[4].Value8, 500);
	TestEqual(TEXT("last row EntryId"), All[8].EntryId, 9);
	TestEqual(TEXT("last row Value1 equals row 1"), All[8].Value1, 720000);
	TestEqual(TEXT("last row Value4 equals row 1"), All[8].Value4, 1000000);
	TestEqual(TEXT("last row Value5 equals row 1"), All[8].Value5, 100);
	TestEqual(TEXT("last row Value8 equals row 1"), All[8].Value8, 60);

	int32 BadOrder = 0;
	int32 Unfindable = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		if (Index > 0 && All[Index - 1].EntryId >= All[Index].EntryId)
		{
			++BadOrder;
		}
		const FLXJInsDGRankStandardDef* Found =
			LXJInsDGRankStandards::FindByEntryId(All[Index].EntryId);
		if (!Found || Found->EntryId != All[Index].EntryId
			|| Found->Value1 != All[Index].Value1 || Found->Value2 != All[Index].Value2
			|| Found->Value3 != All[Index].Value3 || Found->Value4 != All[Index].Value4
			|| Found->Value5 != All[Index].Value5 || Found->Value6 != All[Index].Value6
			|| Found->Value7 != All[Index].Value7 || Found->Value8 != All[Index].Value8)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("catalog is sorted ascending by EntryId"), BadOrder, 0);
	TestEqual(TEXT("FindByEntryId finds every catalog row"), Unfindable, 0);

	const FLXJInsDGRankStandardDef* Row2 = LXJInsDGRankStandards::FindByEntryId(2);
	if (TestNotNull(TEXT("EntryId 2 exists"), Row2))
	{
		TestEqual(TEXT("row 2 Value1"), Row2->Value1, 780000);
		TestEqual(TEXT("row 2 Value2"), Row2->Value2, 900000);
		TestEqual(TEXT("row 2 Value3"), Row2->Value3, 1140000);
		TestEqual(TEXT("row 2 Value4"), Row2->Value4, 1300000);
		TestEqual(TEXT("row 2 Value5"), Row2->Value5, 120);
		TestEqual(TEXT("row 2 Value8"), Row2->Value8, 65);
	}
	const FLXJInsDGRankStandardDef* Row3 = LXJInsDGRankStandards::FindByEntryId(3);
	if (TestNotNull(TEXT("EntryId 3 exists"), Row3))
	{
		TestEqual(TEXT("row 3 Value1"), Row3->Value1, 1860000);
		TestEqual(TEXT("row 3 Value4"), Row3->Value4, 2100000);
		TestEqual(TEXT("row 3 Value5"), Row3->Value5, 270);
		TestEqual(TEXT("row 3 Value8"), Row3->Value8, 190);
	}
	TestNull(TEXT("EntryId 0 is not a row"), LXJInsDGRankStandards::FindByEntryId(0));
	TestNull(TEXT("EntryId 10 is not a row"), LXJInsDGRankStandards::FindByEntryId(10));
	TestNull(TEXT("EntryId -1 is not a row"), LXJInsDGRankStandards::FindByEntryId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
