#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJFlagNpcInfo.h"
#include "LXJFlagNpcInfoTable.h"
#include "Engine/DataTable.h"

// LXJ-645: the imported DataTable asset is the contract: the 2 client FlagNpcInfo.bin blocks
// (Key without '#' is the row name; Value1..Value7 are the literal integers: GTDAY_FLG
// 3,1,1,1,2,0,0 and SGDAY_FLG 3,1,1,2,2,2,3).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJFlagNpcInfoTableTest,
	"LingXuJie.FlagNpcInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJFlagNpcInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_FlagNpcInfo.DT_FlagNpcInfo"));
	if (!TestNotNull(TEXT("flag npc info table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 2 client FlagNpcInfo.bin rows are present"),
		Table->GetRowMap().Num(), 2);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 V[7];
	};
	const FAnchor Anchors[] = {
		{ TEXT("GTDAY_FLG"), { 3, 1, 1, 1, 2, 0, 0 } },
		{ TEXT("SGDAY_FLG"), { 3, 1, 1, 2, 2, 2, 3 } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJFlagNpcInfoRow* Row = Table->FindRow<FLXJFlagNpcInfoRow>(
			FName(Anchor.RowName), TEXT("FlagNpcInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s Key"), *Tag), Row->Key,
			FString(Anchor.RowName));
		TestEqual(*FString::Printf(TEXT("%s Value1"), *Tag), Row->Value1, Anchor.V[0]);
		TestEqual(*FString::Printf(TEXT("%s Value2"), *Tag), Row->Value2, Anchor.V[1]);
		TestEqual(*FString::Printf(TEXT("%s Value3"), *Tag), Row->Value3, Anchor.V[2]);
		TestEqual(*FString::Printf(TEXT("%s Value4"), *Tag), Row->Value4, Anchor.V[3]);
		TestEqual(*FString::Printf(TEXT("%s Value5"), *Tag), Row->Value5, Anchor.V[4]);
		TestEqual(*FString::Printf(TEXT("%s Value6"), *Tag), Row->Value6, Anchor.V[5]);
		TestEqual(*FString::Printf(TEXT("%s Value7"), *Tag), Row->Value7, Anchor.V[6]);
	}

	int32 BadRowNames = 0;
	int32 KeyMinLength = MAX_int32;
	int32 ValueMin = MAX_int32;
	int32 ValueMax = MIN_int32;
	TSet<FString> Keys;

	// Column 0 of the CSV (the row name) must equal the Key field on every row, with the source
	// case preserved. Official UDataTable row lookup goes through FName, whose comparisons
	// ignore case, so "gtday_flg" resolving to the GTDAY_FLG row is engine behaviour; the exact
	// stored case is asserted here instead of claiming that the row map lookup is case sensitive.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJFlagNpcInfoRow* Row = Table->FindRow<FLXJFlagNpcInfoRow>(
			Pair.Key, TEXT("FlagNpcInfoTableTest"), false);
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
		ValueMin = FMath::Min(ValueMin, FMath::Min(Row->Value1, Row->Value2));
		ValueMin = FMath::Min(ValueMin, FMath::Min(Row->Value3, Row->Value4));
		ValueMin = FMath::Min(ValueMin, FMath::Min(Row->Value5, Row->Value6));
		ValueMin = FMath::Min(ValueMin, Row->Value7);
		ValueMax = FMath::Max(ValueMax, FMath::Max(Row->Value1, Row->Value2));
		ValueMax = FMath::Max(ValueMax, FMath::Max(Row->Value3, Row->Value4));
		ValueMax = FMath::Max(ValueMax, FMath::Max(Row->Value5, Row->Value6));
		ValueMax = FMath::Max(ValueMax, Row->Value7);
	}
	TestEqual(TEXT("row names equal the Key on all 2 rows"), BadRowNames, 0);
	TestEqual(TEXT("Key has 2 distinct values"), Keys.Num(), 2);
	TestEqual(TEXT("row names are exactly GTDAY_FLG/SGDAY_FLG"),
		Keys.Contains(TEXT("GTDAY_FLG")) && Keys.Contains(TEXT("SGDAY_FLG")) ? 1 : 0, 1);
	TestEqual(TEXT("shortest Key length"), KeyMinLength, 9);
	TestEqual(TEXT("Value minimum"), ValueMin, 0);
	TestEqual(TEXT("Value maximum"), ValueMax, 3);

	TestEqual(TEXT("Key SGDAY_FLG exists"), Table->FindRow<FLXJFlagNpcInfoRow>(
		FName(TEXT("SGDAY_FLG")), TEXT("FlagNpcInfoTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("Key #GTDAY_FLG is not a row"), Table->FindRow<FLXJFlagNpcInfoRow>(
		FName(TEXT("#GTDAY_FLG")), TEXT("FlagNpcInfoTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("Key X is not a row"), Table->FindRow<FLXJFlagNpcInfoRow>(
		FName(TEXT("X")), TEXT("FlagNpcInfoTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-645: the read-only reader returns the same contract in source block order
// (GTDAY_FLG, SGDAY_FLG).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJFlagNpcInfoReaderTest,
	"LingXuJie.FlagNpcInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJFlagNpcInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJFlagNpcInfoDef>& All = LXJFlagNpcInfos::All();
	if (!TestEqual(TEXT("reader returns all 2 client rows"), All.Num(), 2))
	{
		return false;
	}
	TestEqual(TEXT("first row Key"), All[0].Key, FString(TEXT("GTDAY_FLG")));
	TestEqual(TEXT("first row Value1"), All[0].Value1, 3);
	TestEqual(TEXT("first row Value2"), All[0].Value2, 1);
	TestEqual(TEXT("first row Value3"), All[0].Value3, 1);
	TestEqual(TEXT("first row Value4"), All[0].Value4, 1);
	TestEqual(TEXT("first row Value5"), All[0].Value5, 2);
	TestEqual(TEXT("first row Value6"), All[0].Value6, 0);
	TestEqual(TEXT("first row Value7"), All[0].Value7, 0);
	TestEqual(TEXT("last row Key"), All[1].Key, FString(TEXT("SGDAY_FLG")));
	TestEqual(TEXT("last row Value1"), All[1].Value1, 3);
	TestEqual(TEXT("last row Value2"), All[1].Value2, 1);
	TestEqual(TEXT("last row Value3"), All[1].Value3, 1);
	TestEqual(TEXT("last row Value4"), All[1].Value4, 2);
	TestEqual(TEXT("last row Value5"), All[1].Value5, 2);
	TestEqual(TEXT("last row Value6"), All[1].Value6, 2);
	TestEqual(TEXT("last row Value7"), All[1].Value7, 3);

	int32 Unfindable = 0;
	for (const FLXJFlagNpcInfoDef& Def : All)
	{
		const FLXJFlagNpcInfoDef* Found = LXJFlagNpcInfos::FindByKey(Def.Key);
		if (!Found || Found->Key != Def.Key || Found->Value1 != Def.Value1 ||
			Found->Value2 != Def.Value2 || Found->Value3 != Def.Value3 ||
			Found->Value4 != Def.Value4 || Found->Value5 != Def.Value5 ||
			Found->Value6 != Def.Value6 || Found->Value7 != Def.Value7)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindByKey finds every catalog row"), Unfindable, 0);

	const FLXJFlagNpcInfoDef* Sgday = LXJFlagNpcInfos::FindByKey(TEXT("SGDAY_FLG"));
	if (TestNotNull(TEXT("Key SGDAY_FLG exists"), Sgday))
	{
		TestEqual(TEXT("SGDAY_FLG Value7"), Sgday->Value7, 3);
	}
	const FLXJFlagNpcInfoDef* Gtday = LXJFlagNpcInfos::FindByKey(TEXT("GTDAY_FLG"));
	if (TestNotNull(TEXT("Key GTDAY_FLG exists"), Gtday))
	{
		TestEqual(TEXT("GTDAY_FLG Value4"), Gtday->Value4, 1);
	}
	TestNull(TEXT("Key #GTDAY_FLG is not a row"), LXJFlagNpcInfos::FindByKey(TEXT("#GTDAY_FLG")));
	TestNull(TEXT("Key gtday_flg is not a row"), LXJFlagNpcInfos::FindByKey(TEXT("gtday_flg")));
	TestNull(TEXT("empty Key is not a row"), LXJFlagNpcInfos::FindByKey(TEXT("")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
