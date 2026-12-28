#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJPreLoad.h"
#include "LXJPreLoadTable.h"
#include "Engine/DataTable.h"

// LXJ-612: the imported DataTable asset is the contract: the 15 client #MAPNUM rows of
// Client/PreLoadData.bin, with the literal client monster id lists on the anchor rows.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPreLoadTableTest, "LingXuJie.PreLoad.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPreLoadTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_PreLoad.DT_PreLoad"));
	if (!TestNotNull(TEXT("preload table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 15 client #MAPNUM rows are present"), Table->GetRowMap().Num(), 15);

	struct FAnchor
	{
		int32 MapId;
		const TCHAR* MonsterIds;
	};
	const FAnchor Anchors[] = {
		{ 6, TEXT("16 17 20 21 22 23 25 26 27 28") },
		{ 17, TEXT("1 5 6 7 9 10 11 12 13 14 15") },
		{ 18, TEXT("1 5 6 7 9 10") },
		{ 59, TEXT("20 21 22 23 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40") },
		{ 65, TEXT("1 5 6 7 9 10") },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FString RowName = FString::FromInt(Anchor.MapId);
		const FLXJPreLoadRow* Row = Table->FindRow<FLXJPreLoadRow>(FName(*RowName), TEXT("PreLoadTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.MapId), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %d"), Anchor.MapId);
		TestEqual(*FString::Printf(TEXT("%s MapId"), *Tag), Row->MapId, Anchor.MapId);
		TestEqual(*FString::Printf(TEXT("%s MonsterIds"), *Tag), Row->MonsterIds, FString(Anchor.MonsterIds));
		TArray<FString> Parts;
		Row->MonsterIds.ParseIntoArray(Parts, TEXT(" "), true);
		TestEqual(*FString::Printf(TEXT("%s MonsterCount"), *Tag), Row->MonsterCount, Parts.Num());
	}
	int32 Total = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJPreLoadRow* Row = Table->FindRow<FLXJPreLoadRow>(Pair.Key, TEXT("PreLoadTableTest"), false);
		if (Row)
		{
			TestEqual(*FString::Printf(TEXT("row %s name is the decimal MapId"), *Pair.Key.ToString()),
				Pair.Key.ToString(), FString::FromInt(Row->MapId));
			TArray<FString> Parts;
			Row->MonsterIds.ParseIntoArray(Parts, TEXT(" "), true);
			TestEqual(*FString::Printf(TEXT("row %s MonsterCount matches its id list"), *Pair.Key.ToString()),
				Row->MonsterCount, Parts.Num());
			Total += Parts.Num();
		}
	}
	TestEqual(TEXT("all 179 client monster references are present"), Total, 179);
	return true;
}

// LXJ-612: the C++ reader is filled from DT_PreLoad and returns null for unknown map ids.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPreLoadReaderTest, "LingXuJie.PreLoad.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPreLoadReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 15 rows"), LXJPreLoad::All().Num(), 15);

	const FLXJPreLoadDef* Map17 = LXJPreLoad::FindMap(17);
	if (TestNotNull(TEXT("map 17 exists"), Map17))
	{
		TestEqual(TEXT("map 17 MonsterCount"), Map17->MonsterCount, 11);
		TestEqual(TEXT("map 17 MonsterIds"), Map17->MonsterIds.Num(), 11);
		if (Map17->MonsterIds.Num() == 11)
		{
			TestEqual(TEXT("map 17 first monster id"), Map17->MonsterIds[0], 1);
			TestEqual(TEXT("map 17 last monster id"), Map17->MonsterIds[10], 15);
		}
	}

	const FLXJPreLoadDef* Map65 = LXJPreLoad::FindMap(65);
	if (TestNotNull(TEXT("map 65 exists"), Map65))
	{
		TestEqual(TEXT("map 65 MonsterCount"), Map65->MonsterCount, 6);
		TestEqual(TEXT("map 65 MonsterIds"), Map65->MonsterIds.Num(), 6);
	}

	TestNull(TEXT("map 1 is not in the client preload table"), LXJPreLoad::FindMap(1));
	TestNull(TEXT("map 0 is not a client row"), LXJPreLoad::FindMap(0));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
