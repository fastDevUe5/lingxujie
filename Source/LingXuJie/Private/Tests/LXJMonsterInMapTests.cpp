#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJMonsterInMap.h"
#include "LXJMonsterInMapTable.h"
#include "Engine/DataTable.h"

// LXJ-610: the imported DataTable asset is the contract: all 14 client MonsterInfoInMap rows, with
// the literal client values on the anchor rows (MapId/MapName decoded, RangeMin/RangeMax inferred).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJMonsterInMapTableTest, "LingXuJie.MonsterInMap.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJMonsterInMapTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_MonsterInMap.DT_MonsterInMap"));
	if (!TestNotNull(TEXT("monster in map table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 14 client MonsterInfoInMap rows are present"), Table->GetRowMap().Num(), 14);

	struct FAnchor
	{
		int32 MapId;
		const TCHAR* MapName;
		int32 RangeMin;
		int32 RangeMax;
	};
	const FAnchor Anchors[] = {
		{ 2, TEXT("태산남쪽"), 46, 51 },
		{ 9, TEXT("막고굴입구"), 35, 42 },
		{ 10, TEXT("숭산"), 53, 61 },
		{ 11, TEXT("용문석굴"), 37, 44 },
		{ 14, TEXT("만리장성"), 74, 80 },
		{ 18, TEXT("돈황"), 80, 84 },
		{ 21, TEXT("막고굴1층"), 45, 47 },
		{ 25, TEXT("동정호"), 42, 50 },
		{ 35, TEXT("황하"), 29, 36 },
		{ 66, TEXT("황하주변"), 45, 51 },
		{ 67, TEXT("용문석굴입구"), 29, 36 },
		{ 68, TEXT("태산정상"), 52, 60 },
		{ 69, TEXT("태산북쪽"), 66, 74 },
		{ 70, TEXT("소림사"), 61, 69 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FString RowName = FString::FromInt(Anchor.MapId);
		const FLXJMonsterInMapRow* Row = Table->FindRow<FLXJMonsterInMapRow>(FName(*RowName), TEXT("MonsterInMapTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.MapId), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %d"), Anchor.MapId);
		TestEqual(*FString::Printf(TEXT("%s MapId"), *Tag), Row->MapId, Anchor.MapId);
		TestEqual(*FString::Printf(TEXT("%s MapName"), *Tag), Row->MapName, FString(Anchor.MapName));
		TestEqual(*FString::Printf(TEXT("%s RangeMin"), *Tag), Row->RangeMin, Anchor.RangeMin);
		TestEqual(*FString::Printf(TEXT("%s RangeMax"), *Tag), Row->RangeMax, Anchor.RangeMax);
	}
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJMonsterInMapRow* Row = Table->FindRow<FLXJMonsterInMapRow>(Pair.Key, TEXT("MonsterInMapTableTest"), false);
		if (Row)
		{
			TestTrue(*FString::Printf(TEXT("row %s RangeMin <= RangeMax"), *Pair.Key.ToString()), Row->RangeMin <= Row->RangeMax);
		}
	}
	return true;
}

// LXJ-610: the C++ reader is filled from DT_MonsterInMap and returns null for unknown ids.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJMonsterInMapReaderTest, "LingXuJie.MonsterInMap.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJMonsterInMapReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 14 rows"), LXJMonsterInMap::All().Num(), 14);

	const FLXJMonsterInMapDef* Dunhuang = LXJMonsterInMap::FindMap(18);
	if (TestNotNull(TEXT("map 18 exists"), Dunhuang))
	{
		TestEqual(TEXT("map 18 MapName"), Dunhuang->MapName, FString(TEXT("돈황")));
		TestEqual(TEXT("map 18 RangeMin"), Dunhuang->RangeMin, 80);
		TestEqual(TEXT("map 18 RangeMax"), Dunhuang->RangeMax, 84);
	}

	const FLXJMonsterInMapDef* Entrance = LXJMonsterInMap::FindMap(9);
	if (TestNotNull(TEXT("map 9 exists"), Entrance))
	{
		TestEqual(TEXT("map 9 MapName"), Entrance->MapName, FString(TEXT("막고굴입구")));
		TestEqual(TEXT("map 9 RangeMin"), Entrance->RangeMin, 35);
		TestEqual(TEXT("map 9 RangeMax"), Entrance->RangeMax, 42);
	}

	TestNull(TEXT("map 17 is not in the client table"), LXJMonsterInMap::FindMap(17));
	TestNull(TEXT("unknown map ids return null"), LXJMonsterInMap::FindMap(99999));
	TestNull(TEXT("map id 0 is not a client row"), LXJMonsterInMap::FindMap(0));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
