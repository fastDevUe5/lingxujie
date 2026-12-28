#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJPetBuffList.h"
#include "LXJPetBuffListTable.h"
#include "Engine/DataTable.h"

// LXJ-623: the imported DataTable asset is the contract: the 564 client PetBuffList.bin data rows
// (6 tab fields: EntryId, EntryIdCopy, GroupId, Value1, Value2, Flag) after the count header line,
// keyed by the decimal EntryId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPetBuffListTableTest, "LingXuJie.PetBuffList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPetBuffListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_PetBuffList.DT_PetBuffList"));
	if (!TestNotNull(TEXT("pet buff list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 564 client PetBuffList.bin data rows are present"), Table->GetRowMap().Num(), 564);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 EntryId;
		int32 EntryIdCopy;
		int32 GroupId;
		int32 Value1;
		int32 Value2;
		int32 Flag;
	};
	const FAnchor Anchors[] = {
		{ TEXT("1"), 1, 1, 2, 3, 3, 0 },
		{ TEXT("13"), 13, 13, 5, 100, 100, 0 },
		{ TEXT("100"), 100, 100, 11, 100, 20, 0 },
		{ TEXT("390"), 390, 390, 1, 10, 130, 0 },
		{ TEXT("421"), 421, 421, 2, 25, 25, 0 },
		{ TEXT("564"), 564, 564, 15, 100, 34, 0 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJPetBuffListRow* Row = Table->FindRow<FLXJPetBuffListRow>(FName(Anchor.RowName), TEXT("PetBuffListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s EntryId"), *Tag), Row->EntryId, Anchor.EntryId);
		TestEqual(*FString::Printf(TEXT("%s EntryIdCopy"), *Tag), Row->EntryIdCopy, Anchor.EntryIdCopy);
		TestEqual(*FString::Printf(TEXT("%s GroupId"), *Tag), Row->GroupId, Anchor.GroupId);
		TestEqual(*FString::Printf(TEXT("%s Value1"), *Tag), Row->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("%s Value2"), *Tag), Row->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("%s Flag"), *Tag), Row->Flag, Anchor.Flag);
	}

	int32 BadRowNames = 0;
	int32 BadCopies = 0;
	int32 NonZeroFlags = 0;
	int32 Value1Hundred = 0;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	int32 Value2Min = MAX_int32;
	int32 Value2Max = 0;
	TSet<int32> EntryIds;
	TSet<int32> Value2Values;
	TMap<int32, int32> GroupHistogram;
	TMap<int32, int32> Value1Histogram;

	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJPetBuffListRow* Row = Table->FindRow<FLXJPetBuffListRow>(Pair.Key, TEXT("PetBuffListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->EntryId))
		{
			++BadRowNames;
		}
		if (Row->EntryIdCopy != Row->EntryId)
		{
			++BadCopies;
		}
		if (Row->Flag != 0)
		{
			++NonZeroFlags;
		}
		if (Row->Value1 == 100)
		{
			++Value1Hundred;
		}
		EntryIds.Add(Row->EntryId);
		EntryIdMin = FMath::Min(EntryIdMin, Row->EntryId);
		EntryIdMax = FMath::Max(EntryIdMax, Row->EntryId);
		Value2Values.Add(Row->Value2);
		Value2Min = FMath::Min(Value2Min, Row->Value2);
		Value2Max = FMath::Max(Value2Max, Row->Value2);
		GroupHistogram.FindOrAdd(Row->GroupId) += 1;
		Value1Histogram.FindOrAdd(Row->Value1) += 1;
	}

	TestEqual(TEXT("every row name is the decimal EntryId"), BadRowNames, 0);
	TestEqual(TEXT("564 distinct EntryIds"), EntryIds.Num(), 564);
	TestEqual(TEXT("EntryId min"), EntryIdMin, 1);
	TestEqual(TEXT("EntryId max"), EntryIdMax, 564);
	TestEqual(TEXT("EntryIdCopy equals EntryId on every row"), BadCopies, 0);
	TestEqual(TEXT("Flag is 0 on every row"), NonZeroFlags, 0);
	TestEqual(TEXT("100 distinct Value2 values"), Value2Values.Num(), 100);
	TestEqual(TEXT("Value2 min"), Value2Min, 2);
	TestEqual(TEXT("Value2 max"), Value2Max, 140);
	TestEqual(TEXT("31 distinct GroupId values"), GroupHistogram.Num(), 31);
	TestEqual(TEXT("25 distinct Value1 values"), Value1Histogram.Num(), 25);
	TestEqual(TEXT("Value1 == 100 on 493 rows"), Value1Hundred, 493);

	struct FExpectedCount
	{
		int32 Value;
		int32 Count;
	};
	const FExpectedCount ExpectedGroups[] = {
		{ 1, 30 }, { 2, 23 }, { 3, 27 }, { 4, 9 }, { 5, 3 }, { 6, 29 }, { 7, 3 }, { 8, 3 },
		{ 9, 3 }, { 10, 28 }, { 11, 28 }, { 12, 25 }, { 13, 25 }, { 14, 24 }, { 15, 21 },
		{ 16, 15 }, { 17, 17 }, { 18, 17 }, { 19, 17 }, { 20, 21 }, { 21, 21 }, { 22, 16 },
		{ 23, 24 }, { 24, 18 }, { 25, 21 }, { 26, 21 }, { 27, 21 }, { 28, 18 }, { 29, 18 },
		{ 32, 9 }, { 33, 9 },
	};
	for (const FExpectedCount& Expected : ExpectedGroups)
	{
		TestEqual(*FString::Printf(TEXT("GroupId %d row count"), Expected.Value), GroupHistogram.FindRef(Expected.Value), Expected.Count);
	}
	TestEqual(TEXT("GroupId 30 is absent"), GroupHistogram.FindRef(30), 0);
	TestEqual(TEXT("GroupId 31 is absent"), GroupHistogram.FindRef(31), 0);

	const FExpectedCount ExpectedValue1[] = {
		{ 3, 2 }, { 5, 1 }, { 6, 2 }, { 7, 1 }, { 8, 1 }, { 9, 1 }, { 10, 32 }, { 11, 1 },
		{ 12, 2 }, { 14, 2 }, { 15, 1 }, { 16, 2 }, { 17, 1 }, { 18, 2 }, { 19, 1 }, { 20, 3 },
		{ 21, 2 }, { 22, 3 }, { 23, 2 }, { 24, 2 }, { 25, 2 }, { 26, 2 }, { 27, 2 }, { 28, 1 },
		{ 100, 493 },
	};
	for (const FExpectedCount& Expected : ExpectedValue1)
	{
		TestEqual(*FString::Printf(TEXT("Value1 %d row count"), Expected.Value), Value1Histogram.FindRef(Expected.Value), Expected.Count);
	}
	return true;
}

// LXJ-623: the C++ reader is filled from DT_PetBuffList, keeps a deterministic EntryId ascending
// order and exposes FindByEntryId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPetBuffListReaderTest, "LingXuJie.PetBuffList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPetBuffListReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 564 rows"), LXJPetBuffList::All().Num(), 564);
	if (LXJPetBuffList::All().Num() == 564)
	{
		const FLXJPetBuffListDef& First = LXJPetBuffList::All()[0];
		TestEqual(TEXT("first row is EntryId 1"), First.EntryId, 1);
		TestEqual(TEXT("first row EntryIdCopy"), First.EntryIdCopy, 1);
		TestEqual(TEXT("first row GroupId"), First.GroupId, 2);
		TestEqual(TEXT("first row Value1"), First.Value1, 3);
		TestEqual(TEXT("first row Value2"), First.Value2, 3);
		TestEqual(TEXT("first row Flag"), First.Flag, 0);
		const FLXJPetBuffListDef& Last = LXJPetBuffList::All()[563];
		TestEqual(TEXT("last row is EntryId 564"), Last.EntryId, 564);
		TestEqual(TEXT("last row EntryIdCopy"), Last.EntryIdCopy, 564);
		TestEqual(TEXT("last row GroupId"), Last.GroupId, 15);
		TestEqual(TEXT("last row Value1"), Last.Value1, 100);
		TestEqual(TEXT("last row Value2"), Last.Value2, 34);
		TestEqual(TEXT("last row Flag"), Last.Flag, 0);

		bool bAscending = true;
		bool bLookupsMatch = true;
		for (int32 Index = 0; Index < LXJPetBuffList::All().Num(); ++Index)
		{
			const FLXJPetBuffListDef& Def = LXJPetBuffList::All()[Index];
			if (Def.EntryId != Index + 1)
			{
				bAscending = false;
			}
			if (LXJPetBuffList::FindByEntryId(Def.EntryId) != &Def)
			{
				bLookupsMatch = false;
			}
		}
		TestTrue(TEXT("All() is sorted by EntryId 1..564 ascending"), bAscending);
		TestTrue(TEXT("FindByEntryId returns every row of All()"), bLookupsMatch);
	}
	const FLXJPetBuffListDef* Hit = LXJPetBuffList::FindByEntryId(13);
	if (TestNotNull(TEXT("FindByEntryId(13) hits"), Hit))
	{
		TestEqual(TEXT("13 EntryIdCopy"), Hit->EntryIdCopy, 13);
		TestEqual(TEXT("13 GroupId"), Hit->GroupId, 5);
		TestEqual(TEXT("13 Value1"), Hit->Value1, 100);
		TestEqual(TEXT("13 Value2"), Hit->Value2, 100);
	}
	const FLXJPetBuffListDef* HitGroupTwo = LXJPetBuffList::FindByEntryId(421);
	if (TestNotNull(TEXT("FindByEntryId(421) hits"), HitGroupTwo))
	{
		TestEqual(TEXT("421 GroupId"), HitGroupTwo->GroupId, 2);
		TestEqual(TEXT("421 Value1"), HitGroupTwo->Value1, 25);
		TestEqual(TEXT("421 Value2"), HitGroupTwo->Value2, 25);
	}
	TestNull(TEXT("FindByEntryId(0) misses"), LXJPetBuffList::FindByEntryId(0));
	TestNull(TEXT("FindByEntryId(565) misses"), LXJPetBuffList::FindByEntryId(565));
	return true;
}

#endif
