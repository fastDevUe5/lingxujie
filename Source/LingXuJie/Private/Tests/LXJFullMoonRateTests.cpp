#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJFullMoonRate.h"
#include "LXJFullMoonRateTable.h"
#include "Engine/DataTable.h"

// LXJ-632: the imported DataTable asset is the contract: the 3 client FullMoonRate.bin rows
// (Key without '#' is the row name; Value is the literal integer: DUN 0, CHINESECAKE 60,
// NOTHING 40).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJFullMoonRateTableTest,
	"LingXuJie.FullMoonRate.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJFullMoonRateTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_FullMoonRate.DT_FullMoonRate"));
	if (!TestNotNull(TEXT("full moon rate table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 3 client FullMoonRate.bin rows are present"),
		Table->GetRowMap().Num(), 3);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 Value;
	};
	const FAnchor Anchors[] = {
		{ TEXT("DUN"), 0 },
		{ TEXT("CHINESECAKE"), 60 },
		{ TEXT("NOTHING"), 40 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJFullMoonRateRow* Row = Table->FindRow<FLXJFullMoonRateRow>(
			FName(Anchor.RowName), TEXT("FullMoonRateTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s Key"), *Tag), Row->Key,
			FString(Anchor.RowName));
		TestEqual(*FString::Printf(TEXT("%s Value"), *Tag), Row->Value, Anchor.Value);
	}

	int32 BadRowNames = 0;
	int32 KeyMinLength = MAX_int32;
	int32 ValueMin = MAX_int32;
	int32 ValueMax = 0;
	TSet<FString> Keys;

	// Column 0 of the CSV (the row name) must equal the Key field on every row, with the source
	// case preserved. Official UDataTable row lookup goes through FName, whose comparisons
	// ignore case, so "dun" resolving to the DUN row is engine behaviour; the exact stored case is
	// asserted here instead of claiming that the row map lookup is case sensitive.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJFullMoonRateRow* Row = Table->FindRow<FLXJFullMoonRateRow>(
			Pair.Key, TEXT("FullMoonRateTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (!Pair.Key.ToString().Equals(Row->Key, ESearchCase::CaseSensitive))
		{
			++BadRowNames;
		}
		Keys.Add(Row->Key);
		KeyMinLength = FMath::Min(KeyMinLength, Row->Key.Len());
		ValueMin = FMath::Min(ValueMin, Row->Value);
		ValueMax = FMath::Max(ValueMax, Row->Value);
	}
	TestEqual(TEXT("row names equal the Key on all 3 rows"), BadRowNames, 0);
	TestEqual(TEXT("Key has 3 distinct values"), Keys.Num(), 3);
	TestEqual(TEXT("row names are exactly DUN/CHINESECAKE/NOTHING"),
		Keys.Contains(TEXT("DUN")) && Keys.Contains(TEXT("CHINESECAKE"))
			&& Keys.Contains(TEXT("NOTHING")) ? 1 : 0, 1);
	TestEqual(TEXT("shortest Key length"), KeyMinLength, 3);
	TestEqual(TEXT("Value minimum"), ValueMin, 0);
	TestEqual(TEXT("Value maximum"), ValueMax, 60);

	TestEqual(TEXT("Key NOTHING exists"), Table->FindRow<FLXJFullMoonRateRow>(
		FName(TEXT("NOTHING")), TEXT("FullMoonRateTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("Key #DUN is not a row"), Table->FindRow<FLXJFullMoonRateRow>(
		FName(TEXT("#DUN")), TEXT("FullMoonRateTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("Key X is not a row"), Table->FindRow<FLXJFullMoonRateRow>(
		FName(TEXT("X")), TEXT("FullMoonRateTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-632: the read-only reader returns the same contract in source file order
// (DUN, CHINESECAKE, NOTHING).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJFullMoonRateReaderTest,
	"LingXuJie.FullMoonRate.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJFullMoonRateReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJFullMoonRateDef>& All = LXJFullMoonRates::All();
	if (!TestEqual(TEXT("reader returns all 3 client rows"), All.Num(), 3))
	{
		return false;
	}
	TestEqual(TEXT("first row Key"), All[0].Key, FString(TEXT("DUN")));
	TestEqual(TEXT("first row Value"), All[0].Value, 0);
	TestEqual(TEXT("second row Key"), All[1].Key, FString(TEXT("CHINESECAKE")));
	TestEqual(TEXT("second row Value"), All[1].Value, 60);
	TestEqual(TEXT("last row Key"), All[2].Key, FString(TEXT("NOTHING")));
	TestEqual(TEXT("last row Value"), All[2].Value, 40);

	int32 Unfindable = 0;
	for (const FLXJFullMoonRateDef& Def : All)
	{
		const FLXJFullMoonRateDef* Found = LXJFullMoonRates::FindByKey(Def.Key);
		if (!Found || Found->Key != Def.Key || Found->Value != Def.Value)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindByKey finds every catalog row"), Unfindable, 0);

	const FLXJFullMoonRateDef* ChineseCake = LXJFullMoonRates::FindByKey(TEXT("CHINESECAKE"));
	if (TestNotNull(TEXT("Key CHINESECAKE exists"), ChineseCake))
	{
		TestEqual(TEXT("CHINESECAKE Value"), ChineseCake->Value, 60);
	}
	const FLXJFullMoonRateDef* Nothing = LXJFullMoonRates::FindByKey(TEXT("NOTHING"));
	if (TestNotNull(TEXT("Key NOTHING exists"), Nothing))
	{
		TestEqual(TEXT("NOTHING Value"), Nothing->Value, 40);
	}
	TestNull(TEXT("Key #DUN is not a row"), LXJFullMoonRates::FindByKey(TEXT("#DUN")));
	TestNull(TEXT("Key dun is not a row"), LXJFullMoonRates::FindByKey(TEXT("dun")));
	TestNull(TEXT("empty Key is not a row"), LXJFullMoonRates::FindByKey(TEXT("")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
