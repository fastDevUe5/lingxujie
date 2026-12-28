#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJGuildLevel.h"
#include "LXJGuildLevelTable.h"
#include "Engine/DataTable.h"

// LXJ-629: the imported DataTable asset is the contract: the 4 client GuildLevel.bin data lines
// (one bare decimal integer each; EntryId = 1-based line number, Value = the literal integer)
// keyed by the decimal EntryId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJGuildLevelTableTest,
	"LingXuJie.GuildLevel.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJGuildLevelTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_GuildLevel.DT_GuildLevel"));
	if (!TestNotNull(TEXT("guild level table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 4 client GuildLevel.bin data rows are present"),
		Table->GetRowMap().Num(), 4);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 EntryId;
		int32 Value;
	};
	const FAnchor Anchors[] = {
		{ TEXT("1"), 1, 100000 },
		{ TEXT("2"), 2, 300000 },
		{ TEXT("3"), 3, 500000 },
		{ TEXT("4"), 4, 1000000 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJGuildLevelRow* Row = Table->FindRow<FLXJGuildLevelRow>(
			FName(Anchor.RowName), TEXT("GuildLevelTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s EntryId"), *Tag), Row->EntryId, Anchor.EntryId);
		TestEqual(*FString::Printf(TEXT("%s Value"), *Tag), Row->Value, Anchor.Value);
	}

	int32 BadRowNames = 0;
	int32 NonPositiveValues = 0;
	TSet<int32> EntryIds;
	TSet<int32> Values;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	int32 ValueMin = MAX_int32;
	int32 ValueMax = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJGuildLevelRow* Row = Table->FindRow<FLXJGuildLevelRow>(Pair.Key,
			TEXT("GuildLevelTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->EntryId))
		{
			++BadRowNames;
		}
		if (Row->Value <= 0)
		{
			++NonPositiveValues;
		}
		EntryIds.Add(Row->EntryId);
		Values.Add(Row->Value);
		EntryIdMin = FMath::Min(EntryIdMin, Row->EntryId);
		EntryIdMax = FMath::Max(EntryIdMax, Row->EntryId);
		ValueMin = FMath::Min(ValueMin, Row->Value);
		ValueMax = FMath::Max(ValueMax, Row->Value);
	}
	TestEqual(TEXT("row names equal the decimal EntryId on all 4 rows"), BadRowNames, 0);
	TestEqual(TEXT("EntryId has 4 distinct values"), EntryIds.Num(), 4);
	TestEqual(TEXT("EntryId minimum"), EntryIdMin, 1);
	TestEqual(TEXT("EntryId maximum"), EntryIdMax, 4);
	TestEqual(TEXT("Value has 4 distinct values"), Values.Num(), 4);
	TestEqual(TEXT("Value minimum"), ValueMin, 100000);
	TestEqual(TEXT("Value maximum"), ValueMax, 1000000);
	TestEqual(TEXT("no Value is zero or negative"), NonPositiveValues, 0);

	// Strictly ascending values in EntryId order (1..4): 100000 < 300000 < 500000 < 1000000.
	const int32 OrderedValues[] = { 100000, 300000, 500000, 1000000 };
	int32 BadOrder = 0;
	int32 BadOrderedValue = 0;
	for (int32 Index = 0; Index < 4; ++Index)
	{
		const FLXJGuildLevelRow* Row = Table->FindRow<FLXJGuildLevelRow>(
			FName(*FString::FromInt(Index + 1)), TEXT("GuildLevelTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Row->Value != OrderedValues[Index])
		{
			++BadOrderedValue;
		}
		if (Index > 0 && OrderedValues[Index - 1] >= OrderedValues[Index])
		{
			++BadOrder;
		}
	}
	TestEqual(TEXT("values by EntryId 1..4 are 100000/300000/500000/1000000"), BadOrderedValue, 0);
	TestEqual(TEXT("values by EntryId are strictly ascending"), BadOrder, 0);
	TestEqual(TEXT("EntryId 4 exists"), Table->FindRow<FLXJGuildLevelRow>(FName(TEXT("4")),
		TEXT("GuildLevelTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("EntryId 5 is not a row"), Table->FindRow<FLXJGuildLevelRow>(
		FName(TEXT("5")), TEXT("GuildLevelTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("EntryId 0 is not a row"), Table->FindRow<FLXJGuildLevelRow>(
		FName(TEXT("0")), TEXT("GuildLevelTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-629: the read-only reader returns the same contract, sorted by EntryId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJGuildLevelReaderTest,
	"LingXuJie.GuildLevel.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJGuildLevelReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJGuildLevelDef>& All = LXJGuildLevels::All();
	if (!TestEqual(TEXT("reader returns all 4 client rows"), All.Num(), 4))
	{
		return false;
	}
	TestEqual(TEXT("first row EntryId"), All[0].EntryId, 1);
	TestEqual(TEXT("first row Value"), All[0].Value, 100000);
	TestEqual(TEXT("second row Value"), All[1].Value, 300000);
	TestEqual(TEXT("third row Value"), All[2].Value, 500000);
	TestEqual(TEXT("last row EntryId"), All[3].EntryId, 4);
	TestEqual(TEXT("last row Value"), All[3].Value, 1000000);

	int32 BadOrder = 0;
	int32 Unfindable = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		if (Index > 0 && All[Index - 1].EntryId >= All[Index].EntryId)
		{
			++BadOrder;
		}
		const FLXJGuildLevelDef* Found = LXJGuildLevels::FindByEntryId(All[Index].EntryId);
		if (!Found || Found->EntryId != All[Index].EntryId || Found->Value != All[Index].Value)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("catalog is sorted ascending by EntryId"), BadOrder, 0);
	TestEqual(TEXT("FindByEntryId finds every catalog row"), Unfindable, 0);

	const FLXJGuildLevelDef* Level2 = LXJGuildLevels::FindByEntryId(2);
	if (TestNotNull(TEXT("EntryId 2 exists"), Level2))
	{
		TestEqual(TEXT("row 2 Value"), Level2->Value, 300000);
	}
	const FLXJGuildLevelDef* Level3 = LXJGuildLevels::FindByEntryId(3);
	if (TestNotNull(TEXT("EntryId 3 exists"), Level3))
	{
		TestEqual(TEXT("row 3 Value"), Level3->Value, 500000);
	}
	TestNull(TEXT("EntryId 0 is not a row"), LXJGuildLevels::FindByEntryId(0));
	TestNull(TEXT("EntryId 5 is not a row"), LXJGuildLevels::FindByEntryId(5));
	TestNull(TEXT("EntryId -1 is not a row"), LXJGuildLevels::FindByEntryId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
