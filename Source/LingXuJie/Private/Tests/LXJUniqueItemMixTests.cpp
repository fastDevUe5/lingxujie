#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJUniqueItemMix.h"
#include "LXJUniqueItemMixTable.h"
#include "Engine/DataTable.h"

// LXJ-626: the imported DataTable asset is the contract: the 126 client UniqueItemMixList.bin
// data rows (14 tab fields: ResultItemId, ResultCount, BaseItemId, BaseCount, Item1Id..Item5Count)
// keyed by the decimal ResultItemId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJUniqueItemMixTableTest,
	"LingXuJie.UniqueItemMix.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJUniqueItemMixTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_UniqueItemMixList.DT_UniqueItemMixList"));
	if (!TestNotNull(TEXT("unique item mix table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 126 client UniqueItemMixList.bin data rows are present"),
		Table->GetRowMap().Num(), 126);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 Values[14];
	};
	const FAnchor Anchors[] = {
		{ TEXT("37500"), { 37500, 1, 37500, 1, 37501, 25, 37505, 24, 37509, 24, 37513, 23, 37517, 4 } },
		{ TEXT("37503"), { 37503, 1, 37500, 1, 37504, 10, 37508, 38, 37512, 30, 37516, 21, 37520, 1 } },
		{ TEXT("37521"), { 37521, 1, 37521, 1, 37522, 25, 37526, 24, 37530, 24, 37534, 23, 37538, 4 } },
		{ TEXT("65093"), { 65093, 1, 65076, 1, 65094, 20, 65082, 30, 65086, 24, 65090, 23, 65094, 3 } },
		{ TEXT("65095"), { 65095, 1, 65076, 1, 65096, 10, 65084, 38, 65088, 30, 65092, 21, 65096, 1 } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJUniqueItemMixRow* Row = Table->FindRow<FLXJUniqueItemMixRow>(FName(Anchor.RowName),
			TEXT("UniqueItemMixTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s ResultItemId"), *Tag), Row->ResultItemId, Anchor.Values[0]);
		TestEqual(*FString::Printf(TEXT("%s ResultCount"), *Tag), Row->ResultCount, Anchor.Values[1]);
		TestEqual(*FString::Printf(TEXT("%s BaseItemId"), *Tag), Row->BaseItemId, Anchor.Values[2]);
		TestEqual(*FString::Printf(TEXT("%s BaseCount"), *Tag), Row->BaseCount, Anchor.Values[3]);
		TestEqual(*FString::Printf(TEXT("%s Item1Id"), *Tag), Row->Item1Id, Anchor.Values[4]);
		TestEqual(*FString::Printf(TEXT("%s Item1Count"), *Tag), Row->Item1Count, Anchor.Values[5]);
		TestEqual(*FString::Printf(TEXT("%s Item2Id"), *Tag), Row->Item2Id, Anchor.Values[6]);
		TestEqual(*FString::Printf(TEXT("%s Item2Count"), *Tag), Row->Item2Count, Anchor.Values[7]);
		TestEqual(*FString::Printf(TEXT("%s Item3Id"), *Tag), Row->Item3Id, Anchor.Values[8]);
		TestEqual(*FString::Printf(TEXT("%s Item3Count"), *Tag), Row->Item3Count, Anchor.Values[9]);
		TestEqual(*FString::Printf(TEXT("%s Item4Id"), *Tag), Row->Item4Id, Anchor.Values[10]);
		TestEqual(*FString::Printf(TEXT("%s Item4Count"), *Tag), Row->Item4Count, Anchor.Values[11]);
		TestEqual(*FString::Printf(TEXT("%s Item5Id"), *Tag), Row->Item5Id, Anchor.Values[12]);
		TestEqual(*FString::Printf(TEXT("%s Item5Count"), *Tag), Row->Item5Count, Anchor.Values[13]);
	}

	int32 BadRowNames = 0;
	int32 BadResultCount = 0;
	int32 BadBaseCount = 0;
	int32 BadItem1Relation = 0;
	int32 BadCountSum = 0;
	int32 ResultIdMin = MAX_int32;
	int32 ResultIdMax = 0;
	TSet<int32> ResultIds;
	TSet<int32> BaseIds;
	TSet<int32> DistinctIds[4];
	TMap<int32, int32> Item1Counts;
	TMap<int32, int32> Item2Counts;
	TMap<int32, int32> Item3Counts;
	TMap<int32, int32> Item4Counts;
	TMap<int32, int32> Item5Counts;

	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJUniqueItemMixRow* Row = Table->FindRow<FLXJUniqueItemMixRow>(Pair.Key,
			TEXT("UniqueItemMixTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->ResultItemId))
		{
			++BadRowNames;
		}
		if (Row->ResultCount != 1)
		{
			++BadResultCount;
		}
		if (Row->BaseCount != 1)
		{
			++BadBaseCount;
		}
		if (Row->Item1Id != Row->ResultItemId + 1)
		{
			++BadItem1Relation;
		}
		const int32 Sum = Row->ResultCount + Row->BaseCount + Row->Item1Count + Row->Item2Count
			+ Row->Item3Count + Row->Item4Count + Row->Item5Count;
		if (Sum != 102)
		{
			++BadCountSum;
		}
		ResultIds.Add(Row->ResultItemId);
		ResultIdMin = FMath::Min(ResultIdMin, Row->ResultItemId);
		ResultIdMax = FMath::Max(ResultIdMax, Row->ResultItemId);
		BaseIds.Add(Row->BaseItemId);
		DistinctIds[0].Add(Row->Item2Id);
		DistinctIds[1].Add(Row->Item3Id);
		DistinctIds[2].Add(Row->Item4Id);
		DistinctIds[3].Add(Row->Item5Id);
		Item1Counts.FindOrAdd(Row->Item1Count)++;
		Item2Counts.FindOrAdd(Row->Item2Count)++;
		Item3Counts.FindOrAdd(Row->Item3Count)++;
		Item4Counts.FindOrAdd(Row->Item4Count)++;
		Item5Counts.FindOrAdd(Row->Item5Count)++;
	}

	TestEqual(TEXT("every row name is the decimal ResultItemId"), BadRowNames, 0);
	TestEqual(TEXT("126 distinct ResultItemIds"), ResultIds.Num(), 126);
	TestEqual(TEXT("ResultItemId min"), ResultIdMin, 37500);
	TestEqual(TEXT("ResultItemId max"), ResultIdMax, 65095);
	TestEqual(TEXT("ResultCount is 1 on all 126 rows"), BadResultCount, 0);
	TestEqual(TEXT("BaseCount is 1 on all 126 rows"), BadBaseCount, 0);
	TestEqual(TEXT("Item1Id equals ResultItemId + 1 on all 126 rows"), BadItem1Relation, 0);
	TestEqual(TEXT("the seven count fields sum to 102 on all 126 rows"), BadCountSum, 0);
	TestEqual(TEXT("18 distinct BaseItemIds"), BaseIds.Num(), 18);
	int32 BaseRowsEachSeven = 1;
	TMap<int32, int32> BaseCounts;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJUniqueItemMixRow* Row = Table->FindRow<FLXJUniqueItemMixRow>(Pair.Key,
			TEXT("UniqueItemMixTableTest"), false);
		if (Row)
		{
			BaseCounts.FindOrAdd(Row->BaseItemId)++;
		}
	}
	for (const TPair<int32, int32>& Entry : BaseCounts)
	{
		if (Entry.Value != 7)
		{
			BaseRowsEachSeven = 0;
		}
	}
	TestEqual(TEXT("every BaseItemId is on 7 rows"), BaseRowsEachSeven, 1);
	TestEqual(TEXT("72 distinct Item2Ids"), DistinctIds[0].Num(), 72);
	TestEqual(TEXT("72 distinct Item3Ids"), DistinctIds[1].Num(), 72);
	TestEqual(TEXT("72 distinct Item4Ids"), DistinctIds[2].Num(), 72);
	TestEqual(TEXT("72 distinct Item5Ids"), DistinctIds[3].Num(), 72);
	TestEqual(TEXT("Item1Count 10 is on 36 rows"), Item1Counts.FindRef(10), 36);
	TestEqual(TEXT("Item1Count 15 is on 36 rows"), Item1Counts.FindRef(15), 36);
	TestEqual(TEXT("Item1Count 20 is on 36 rows"), Item1Counts.FindRef(20), 36);
	TestEqual(TEXT("Item1Count 25 is on 18 rows"), Item1Counts.FindRef(25), 18);
	TestEqual(TEXT("Item2Count 24 is on 18 rows"), Item2Counts.FindRef(24), 18);
	TestEqual(TEXT("Item2Count 30 is on 36 rows"), Item2Counts.FindRef(30), 36);
	TestEqual(TEXT("Item2Count 32 is on 36 rows"), Item2Counts.FindRef(32), 36);
	TestEqual(TEXT("Item2Count 38 is on 36 rows"), Item2Counts.FindRef(38), 36);
	TestEqual(TEXT("Item3Count 24 is on 54 rows"), Item3Counts.FindRef(24), 54);
	TestEqual(TEXT("Item3Count 26 is on 36 rows"), Item3Counts.FindRef(26), 36);
	TestEqual(TEXT("Item3Count 30 is on 36 rows"), Item3Counts.FindRef(30), 36);
	TestEqual(TEXT("Item4Count 21 is on 36 rows"), Item4Counts.FindRef(21), 36);
	TestEqual(TEXT("Item4Count 23 is on 54 rows"), Item4Counts.FindRef(23), 54);
	TestEqual(TEXT("Item4Count 25 is on 36 rows"), Item4Counts.FindRef(25), 36);
	TestEqual(TEXT("Item5Count 1 is on 36 rows"), Item5Counts.FindRef(1), 36);
	TestEqual(TEXT("Item5Count 2 is on 36 rows"), Item5Counts.FindRef(2), 36);
	TestEqual(TEXT("Item5Count 3 is on 36 rows"), Item5Counts.FindRef(3), 36);
	TestEqual(TEXT("Item5Count 4 is on 18 rows"), Item5Counts.FindRef(4), 18);
	return true;
}

// LXJ-626: the C++ reader is filled from DT_UniqueItemMixList, keeps a deterministic ResultItemId
// ascending order and exposes FindByResultItemId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJUniqueItemMixReaderTest,
	"LingXuJie.UniqueItemMix.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJUniqueItemMixReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 126 rows"), LXJUniqueItemMixes::All().Num(), 126);
	if (LXJUniqueItemMixes::All().Num() == 126)
	{
		const FLXJUniqueItemMixDef& First = LXJUniqueItemMixes::All()[0];
		TestEqual(TEXT("first row is ResultItemId 37500"), First.ResultItemId, 37500);
		TestEqual(TEXT("first row ResultCount"), First.ResultCount, 1);
		TestEqual(TEXT("first row BaseItemId"), First.BaseItemId, 37500);
		TestEqual(TEXT("first row BaseCount"), First.BaseCount, 1);
		TestEqual(TEXT("first row Item1Id"), First.Item1Id, 37501);
		TestEqual(TEXT("first row Item1Count"), First.Item1Count, 25);
		TestEqual(TEXT("first row Item2Id"), First.Item2Id, 37505);
		TestEqual(TEXT("first row Item2Count"), First.Item2Count, 24);
		TestEqual(TEXT("first row Item3Id"), First.Item3Id, 37509);
		TestEqual(TEXT("first row Item3Count"), First.Item3Count, 24);
		TestEqual(TEXT("first row Item4Id"), First.Item4Id, 37513);
		TestEqual(TEXT("first row Item4Count"), First.Item4Count, 23);
		TestEqual(TEXT("first row Item5Id"), First.Item5Id, 37517);
		TestEqual(TEXT("first row Item5Count"), First.Item5Count, 4);

		const FLXJUniqueItemMixDef& Last = LXJUniqueItemMixes::All()[125];
		TestEqual(TEXT("last row is ResultItemId 65095"), Last.ResultItemId, 65095);
		TestEqual(TEXT("last row ResultCount"), Last.ResultCount, 1);
		TestEqual(TEXT("last row BaseItemId"), Last.BaseItemId, 65076);
		TestEqual(TEXT("last row BaseCount"), Last.BaseCount, 1);
		TestEqual(TEXT("last row Item1Id"), Last.Item1Id, 65096);
		TestEqual(TEXT("last row Item1Count"), Last.Item1Count, 10);
		TestEqual(TEXT("last row Item2Id"), Last.Item2Id, 65084);
		TestEqual(TEXT("last row Item2Count"), Last.Item2Count, 38);
		TestEqual(TEXT("last row Item3Id"), Last.Item3Id, 65088);
		TestEqual(TEXT("last row Item3Count"), Last.Item3Count, 30);
		TestEqual(TEXT("last row Item4Id"), Last.Item4Id, 65092);
		TestEqual(TEXT("last row Item4Count"), Last.Item4Count, 21);
		TestEqual(TEXT("last row Item5Id"), Last.Item5Id, 65096);
		TestEqual(TEXT("last row Item5Count"), Last.Item5Count, 1);

		bool bAscending = true;
		bool bLookupsMatch = true;
		for (int32 Index = 0; Index < LXJUniqueItemMixes::All().Num(); ++Index)
		{
			const FLXJUniqueItemMixDef& Def = LXJUniqueItemMixes::All()[Index];
			if (Index > 0 && Def.ResultItemId <= LXJUniqueItemMixes::All()[Index - 1].ResultItemId)
			{
				bAscending = false;
			}
			if (LXJUniqueItemMixes::FindByResultItemId(Def.ResultItemId) != &Def)
			{
				bLookupsMatch = false;
			}
		}
		TestTrue(TEXT("All() is sorted by ResultItemId ascending"), bAscending);
		TestTrue(TEXT("FindByResultItemId returns every row of All()"), bLookupsMatch);
	}
	const FLXJUniqueItemMixDef* Hit = LXJUniqueItemMixes::FindByResultItemId(37500);
	if (TestNotNull(TEXT("FindByResultItemId(37500) hits"), Hit))
	{
		TestEqual(TEXT("37500 BaseItemId"), Hit->BaseItemId, 37500);
		TestEqual(TEXT("37500 Item1Id"), Hit->Item1Id, 37501);
		TestEqual(TEXT("37500 Item1Count"), Hit->Item1Count, 25);
		TestEqual(TEXT("37500 Item5Count"), Hit->Item5Count, 4);
	}
	const FLXJUniqueItemMixDef* HitTwo = LXJUniqueItemMixes::FindByResultItemId(65095);
	if (TestNotNull(TEXT("FindByResultItemId(65095) hits"), HitTwo))
	{
		TestEqual(TEXT("65095 BaseItemId"), HitTwo->BaseItemId, 65076);
		TestEqual(TEXT("65095 Item1Id"), HitTwo->Item1Id, 65096);
		TestEqual(TEXT("65095 Item1Count"), HitTwo->Item1Count, 10);
		TestEqual(TEXT("65095 Item2Count"), HitTwo->Item2Count, 38);
		TestEqual(TEXT("65095 Item5Count"), HitTwo->Item5Count, 1);
	}
	TestNull(TEXT("FindByResultItemId(0) misses"), LXJUniqueItemMixes::FindByResultItemId(0));
	TestNull(TEXT("FindByResultItemId(37499) misses"), LXJUniqueItemMixes::FindByResultItemId(37499));
	TestNull(TEXT("FindByResultItemId(65096) misses"), LXJUniqueItemMixes::FindByResultItemId(65096));
	return true;
}

#endif
