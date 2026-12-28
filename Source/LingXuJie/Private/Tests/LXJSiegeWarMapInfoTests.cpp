#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJSiegeWarMapInfo.h"
#include "LXJSiegeWarMapInfoTable.h"
#include "Engine/DataTable.h"

// LXJ-633: the imported DataTable asset is the contract: the 5 client SiegeWarMapInfo.bin rows
// (row name = decimal MapId; Directive VILLAGEMAP, Kind 2, Value 5 on every row).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSiegeWarMapInfoTableTest,
	"LingXuJie.SiegeWarMapInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSiegeWarMapInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_SiegeWarMapInfo.DT_SiegeWarMapInfo"));
	if (!TestNotNull(TEXT("siege war map info table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 5 client SiegeWarMapInfo.bin rows are present"),
		Table->GetRowMap().Num(), 5);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 MapId;
	};
	const FAnchor Anchors[] = {
		{ TEXT("1"), 1 },
		{ TEXT("6"), 6 },
		{ TEXT("7"), 7 },
		{ TEXT("12"), 12 },
		{ TEXT("17"), 17 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJSiegeWarMapInfoRow* Row = Table->FindRow<FLXJSiegeWarMapInfoRow>(
			FName(Anchor.RowName), TEXT("SiegeWarMapInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s Directive"), *Tag), Row->Directive,
			FString(TEXT("VILLAGEMAP")));
		TestEqual(*FString::Printf(TEXT("%s Kind"), *Tag), Row->Kind, 2);
		TestEqual(*FString::Printf(TEXT("%s MapId"), *Tag), Row->MapId, Anchor.MapId);
		TestEqual(*FString::Printf(TEXT("%s Value"), *Tag), Row->Value, 5);
	}

	int32 BadRowNames = 0;
	int32 MapIdMin = MAX_int32;
	int32 MapIdMax = 0;
	TSet<int32> MapIds;

	// Column 0 of the CSV (the row name) must equal the decimal MapId field on every row.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJSiegeWarMapInfoRow* Row = Table->FindRow<FLXJSiegeWarMapInfoRow>(
			Pair.Key, TEXT("SiegeWarMapInfoTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (!Pair.Key.ToString().Equals(FString::FromInt(Row->MapId), ESearchCase::CaseSensitive))
		{
			++BadRowNames;
		}
		MapIds.Add(Row->MapId);
		MapIdMin = FMath::Min(MapIdMin, Row->MapId);
		MapIdMax = FMath::Max(MapIdMax, Row->MapId);
	}
	TestEqual(TEXT("row names equal the decimal MapId on all 5 rows"), BadRowNames, 0);
	TestEqual(TEXT("MapId has 5 distinct values"), MapIds.Num(), 5);
	TestEqual(TEXT("row names are exactly 1/6/7/12/17"),
		MapIds.Contains(1) && MapIds.Contains(6) && MapIds.Contains(7)
			&& MapIds.Contains(12) && MapIds.Contains(17) ? 1 : 0, 1);
	TestEqual(TEXT("MapId minimum"), MapIdMin, 1);
	TestEqual(TEXT("MapId maximum"), MapIdMax, 17);

	TestEqual(TEXT("MapId 17 exists"), Table->FindRow<FLXJSiegeWarMapInfoRow>(
		FName(TEXT("17")), TEXT("SiegeWarMapInfoTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("MapId 2 is not a row"), Table->FindRow<FLXJSiegeWarMapInfoRow>(
		FName(TEXT("2")), TEXT("SiegeWarMapInfoTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("END terminator is not a row"), Table->FindRow<FLXJSiegeWarMapInfoRow>(
		FName(TEXT("END")), TEXT("SiegeWarMapInfoTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("#VILLAGEMAP directive is not a row"), Table->FindRow<FLXJSiegeWarMapInfoRow>(
		FName(TEXT("#VILLAGEMAP")), TEXT("SiegeWarMapInfoTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-633: the read-only reader returns the same contract in ascending MapId order
// (1, 6, 7, 12, 17).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSiegeWarMapInfoReaderTest,
	"LingXuJie.SiegeWarMapInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSiegeWarMapInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJSiegeWarMapInfoDef>& All = LXJSiegeWarMapInfos::All();
	if (!TestEqual(TEXT("reader returns all 5 client rows"), All.Num(), 5))
	{
		return false;
	}
	const int32 ExpectedMapIds[] = { 1, 6, 7, 12, 17 };
	for (int32 Index = 0; Index < 5; ++Index)
	{
		const FString Tag = FString::Printf(TEXT("row %d"), Index);
		TestEqual(*FString::Printf(TEXT("%s Directive"), *Tag), All[Index].Directive,
			FString(TEXT("VILLAGEMAP")));
		TestEqual(*FString::Printf(TEXT("%s Kind"), *Tag), All[Index].Kind, 2);
		TestEqual(*FString::Printf(TEXT("%s MapId"), *Tag), All[Index].MapId,
			ExpectedMapIds[Index]);
		TestEqual(*FString::Printf(TEXT("%s Value"), *Tag), All[Index].Value, 5);
	}

	int32 Unfindable = 0;
	for (const FLXJSiegeWarMapInfoDef& Def : All)
	{
		const FLXJSiegeWarMapInfoDef* Found = LXJSiegeWarMapInfos::FindByMapId(Def.MapId);
		if (!Found || Found->MapId != Def.MapId || Found->Kind != Def.Kind
			|| Found->Value != Def.Value || Found->Directive != Def.Directive)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindByMapId finds every catalog row"), Unfindable, 0);

	const FLXJSiegeWarMapInfoDef* Map17 = LXJSiegeWarMapInfos::FindByMapId(17);
	if (TestNotNull(TEXT("MapId 17 exists"), Map17))
	{
		TestEqual(TEXT("MapId 17 Directive"), Map17->Directive, FString(TEXT("VILLAGEMAP")));
		TestEqual(TEXT("MapId 17 Kind"), Map17->Kind, 2);
		TestEqual(TEXT("MapId 17 Value"), Map17->Value, 5);
	}
	const FLXJSiegeWarMapInfoDef* Map1 = LXJSiegeWarMapInfos::FindByMapId(1);
	if (TestNotNull(TEXT("MapId 1 exists"), Map1))
	{
		TestEqual(TEXT("MapId 1 Kind"), Map1->Kind, 2);
		TestEqual(TEXT("MapId 1 Value"), Map1->Value, 5);
	}
	TestNull(TEXT("MapId 0 is not a row"), LXJSiegeWarMapInfos::FindByMapId(0));
	TestNull(TEXT("MapId 2 is not a row"), LXJSiegeWarMapInfos::FindByMapId(2));
	TestNull(TEXT("MapId -1 is not a row"), LXJSiegeWarMapInfos::FindByMapId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
