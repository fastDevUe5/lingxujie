#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJSuryunLevelChange.h"
#include "LXJSuryunLevelChangeTable.h"
#include "Engine/DataTable.h"

namespace LXJSuryunLevelChangeTest
{
	TArray<int32> FlattenRow(const FLXJSuryunLevelChangeRow& Row)
	{
		return { Row.EntryId, Row.Value1, Row.Value2, Row.Value3 };
	}

	TArray<int32> FlattenDef(const FLXJSuryunLevelChangeDef& Def)
	{
		return { Def.EntryId, Def.Value1, Def.Value2, Def.Value3 };
	}

	void ExpectValues(FAutomationTestBase& Test, const FString& Tag,
		const TArray<int32>& Actual, const TArray<int32>& Expected)
	{
		const int32 Count = FMath::Min(Actual.Num(), Expected.Num());
		for (int32 Index = 0; Index < Count; ++Index)
		{
			Test.TestEqual(*FString::Printf(TEXT("%s value[%d]"), *Tag, Index),
				Actual[Index], Expected[Index]);
		}
	}
}

// LXJ-635: the imported DataTable asset is the contract: the 96 client SuryunLevelChange.bin rows
// (row name = decimal EntryId; EntryId 5..100 + signed Value1/Value2/Value3).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSuryunLevelChangeTableTest,
	"LingXuJie.SuryunLevelChange.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSuryunLevelChangeTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_SuryunLevelChange.DT_SuryunLevelChange"));
	if (!TestNotNull(TEXT("suryun level change table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 96 client SuryunLevelChange.bin rows are present"),
		Table->GetRowMap().Num(), 96);

	struct FAnchor
	{
		const TCHAR* RowName;
		TArray<int32> Expected;
	};
	const TArray<FAnchor> Anchors = {
		{ TEXT("5"), { 5, -3, 7, 8 } },
		{ TEXT("6"), { 6, -2, 8, 9 } },
		{ TEXT("8"), { 8, 0, 10, 11 } },
		{ TEXT("32"), { 32, -14, -6, -1 } },
		{ TEXT("53"), { 53, -26, -18, -18 } },
		{ TEXT("69"), { 69, -34, -28, -34 } },
		{ TEXT("100"), { 100, -51, -46, -65 } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJSuryunLevelChangeRow* Row = Table->FindRow<FLXJSuryunLevelChangeRow>(
			FName(Anchor.RowName), TEXT("SuryunLevelChangeTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		LXJSuryunLevelChangeTest::ExpectValues(*this, Tag,
			LXJSuryunLevelChangeTest::FlattenRow(*Row), Anchor.Expected);
	}

	int32 BadRowNames = 0;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	TSet<int32> EntryIds;
	int32 Value1LeValue2 = 0;

	// Column 0 of the CSV (the row name) must equal the decimal EntryId field on every row.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJSuryunLevelChangeRow* Row = Table->FindRow<FLXJSuryunLevelChangeRow>(
			Pair.Key, TEXT("SuryunLevelChangeTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (!Pair.Key.ToString().Equals(FString::FromInt(Row->EntryId), ESearchCase::CaseSensitive))
		{
			++BadRowNames;
		}
		EntryIds.Add(Row->EntryId);
		EntryIdMin = FMath::Min(EntryIdMin, Row->EntryId);
		EntryIdMax = FMath::Max(EntryIdMax, Row->EntryId);
		if (Row->Value1 <= Row->Value2)
		{
			++Value1LeValue2;
		}
	}
	TestEqual(TEXT("row names equal the decimal EntryId on all 96 rows"), BadRowNames, 0);
	TestEqual(TEXT("EntryId has 96 distinct values"), EntryIds.Num(), 96);
	TestEqual(TEXT("EntryId minimum"), EntryIdMin, 5);
	TestEqual(TEXT("EntryId maximum"), EntryIdMax, 100);
	TestEqual(TEXT("Value1 <= Value2 on all 96 rows"), Value1LeValue2, 96);

	TestEqual(TEXT("EntryId 5 exists"), Table->FindRow<FLXJSuryunLevelChangeRow>(
		FName(TEXT("5")), TEXT("SuryunLevelChangeTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("EntryId 4 is not a row"), Table->FindRow<FLXJSuryunLevelChangeRow>(
		FName(TEXT("4")), TEXT("SuryunLevelChangeTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("EntryId 101 is not a row"), Table->FindRow<FLXJSuryunLevelChangeRow>(
		FName(TEXT("101")), TEXT("SuryunLevelChangeTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-635: the read-only reader returns the same contract in ascending EntryId order (5..100).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSuryunLevelChangeReaderTest,
	"LingXuJie.SuryunLevelChange.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSuryunLevelChangeReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJSuryunLevelChangeDef>& All = LXJSuryunLevelChanges::All();
	if (!TestEqual(TEXT("reader returns all 96 client rows"), All.Num(), 96))
	{
		return false;
	}
	for (int32 Index = 0; Index < 96; ++Index)
	{
		TestEqual(*FString::Printf(TEXT("row %d EntryId"), Index), All[Index].EntryId, Index + 5);
	}

	struct FAnchor
	{
		int32 EntryId;
		TArray<int32> Expected;
	};
	const TArray<FAnchor> Anchors = {
		{ 5, { 5, -3, 7, 8 } },
		{ 6, { 6, -2, 8, 9 } },
		{ 8, { 8, 0, 10, 11 } },
		{ 32, { 32, -14, -6, -1 } },
		{ 53, { 53, -26, -18, -18 } },
		{ 69, { 69, -34, -28, -34 } },
		{ 100, { 100, -51, -46, -65 } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJSuryunLevelChangeDef* Found = LXJSuryunLevelChanges::FindByEntryId(Anchor.EntryId);
		if (!TestNotNull(*FString::Printf(TEXT("EntryId %d exists"), Anchor.EntryId), Found))
		{
			continue;
		}
		LXJSuryunLevelChangeTest::ExpectValues(*this,
			FString::Printf(TEXT("EntryId %d"), Anchor.EntryId),
			LXJSuryunLevelChangeTest::FlattenDef(*Found), Anchor.Expected);
	}

	int32 Unfindable = 0;
	for (const FLXJSuryunLevelChangeDef& Def : All)
	{
		const FLXJSuryunLevelChangeDef* Found = LXJSuryunLevelChanges::FindByEntryId(Def.EntryId);
		if (!Found || LXJSuryunLevelChangeTest::FlattenDef(*Found)
				!= LXJSuryunLevelChangeTest::FlattenDef(Def))
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindByEntryId finds every catalog row"), Unfindable, 0);

	TestNull(TEXT("EntryId 0 is not a row"), LXJSuryunLevelChanges::FindByEntryId(0));
	TestNull(TEXT("EntryId 4 is not a row"), LXJSuryunLevelChanges::FindByEntryId(4));
	TestNull(TEXT("EntryId 101 is not a row"), LXJSuryunLevelChanges::FindByEntryId(101));
	TestNull(TEXT("EntryId -1 is not a row"), LXJSuryunLevelChanges::FindByEntryId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
