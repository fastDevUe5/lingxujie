#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJSuryunMonster.h"
#include "LXJSuryunMonsterTable.h"
#include "Engine/DataTable.h"

namespace LXJSuryunMonsterTest
{
	TArray<int32> FlattenRow(const FLXJSuryunMonsterRow& Row)
	{
		return { Row.EntryId,
			Row.Slot1MonsterId, Row.Slot1AuxA, Row.Slot1AuxB,
			Row.Slot2MonsterId, Row.Slot2AuxA, Row.Slot2AuxB,
			Row.Slot3MonsterId, Row.Slot3AuxA, Row.Slot3AuxB,
			Row.Slot4MonsterId, Row.Slot4AuxA, Row.Slot4AuxB,
			Row.Slot5MonsterId, Row.Slot5AuxA, Row.Slot5AuxB };
	}

	TArray<int32> FlattenDef(const FLXJSuryunMonsterDef& Def)
	{
		return { Def.EntryId,
			Def.Slot1MonsterId, Def.Slot1AuxA, Def.Slot1AuxB,
			Def.Slot2MonsterId, Def.Slot2AuxA, Def.Slot2AuxB,
			Def.Slot3MonsterId, Def.Slot3AuxA, Def.Slot3AuxB,
			Def.Slot4MonsterId, Def.Slot4AuxA, Def.Slot4AuxB,
			Def.Slot5MonsterId, Def.Slot5AuxA, Def.Slot5AuxB };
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

// LXJ-634: the imported DataTable asset is the contract: the 100 client SuryunMonster.bin rows
// (row name = decimal EntryId; EntryId + 5 slots of MonsterId/AuxA/AuxB).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSuryunMonsterTableTest,
	"LingXuJie.SuryunMonster.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSuryunMonsterTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_SuryunMonster.DT_SuryunMonster"));
	if (!TestNotNull(TEXT("suryun monster table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 100 client SuryunMonster.bin rows are present"),
		Table->GetRowMap().Num(), 100);

	struct FAnchor
	{
		const TCHAR* RowName;
		TArray<int32> Expected;
	};
	const TArray<FAnchor> Anchors = {
		{ TEXT("1"), { 1, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0 } },
		{ TEXT("5"), { 5, 1, 0, 0, 2, 0, 0, 3, 0, 0, 4, 0, 0, 5, 0, 0 } },
		{ TEXT("10"), { 10, 6, 11, 0, 7, 15, 0, 9, 16, 0, 8, 12, 0, 13, 14, 31 } },
		{ TEXT("32"), { 32, 36, 46, 0, 47, 100, 0, 27, 92, 0, 48, 67, 0, 37, 49, 101 } },
		{ TEXT("80"), { 80, 121, 0, 0, 122, 0, 0, 119, 0, 0, 118, 128, 0, 129, 0, 0 } },
		{ TEXT("100"), { 100, 132, 0, 0, 132, 0, 0, 132, 0, 0, 132, 0, 0, 132, 0, 0 } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJSuryunMonsterRow* Row = Table->FindRow<FLXJSuryunMonsterRow>(
			FName(Anchor.RowName), TEXT("SuryunMonsterTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		LXJSuryunMonsterTest::ExpectValues(*this, Tag,
			LXJSuryunMonsterTest::FlattenRow(*Row), Anchor.Expected);
	}

	int32 BadRowNames = 0;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	TSet<int32> EntryIds;
	TSet<int32> AuxBValues;

	// Column 0 of the CSV (the row name) must equal the decimal EntryId field on every row.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJSuryunMonsterRow* Row = Table->FindRow<FLXJSuryunMonsterRow>(
			Pair.Key, TEXT("SuryunMonsterTableTest"), false);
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
		AuxBValues.Add(Row->Slot1AuxB);
		AuxBValues.Add(Row->Slot2AuxB);
		AuxBValues.Add(Row->Slot3AuxB);
		AuxBValues.Add(Row->Slot4AuxB);
		AuxBValues.Add(Row->Slot5AuxB);
	}
	TestEqual(TEXT("row names equal the decimal EntryId on all 100 rows"), BadRowNames, 0);
	TestEqual(TEXT("EntryId has 100 distinct values"), EntryIds.Num(), 100);
	TestEqual(TEXT("EntryId minimum"), EntryIdMin, 1);
	TestEqual(TEXT("EntryId maximum"), EntryIdMax, 100);
	TestEqual(TEXT("AuxB values are only 0, 31 and 101"), AuxBValues.Num(), 3);

	TestEqual(TEXT("EntryId 100 exists"), Table->FindRow<FLXJSuryunMonsterRow>(
		FName(TEXT("100")), TEXT("SuryunMonsterTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("EntryId 101 is not a row"), Table->FindRow<FLXJSuryunMonsterRow>(
		FName(TEXT("101")), TEXT("SuryunMonsterTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("EntryId 0 is not a row"), Table->FindRow<FLXJSuryunMonsterRow>(
		FName(TEXT("0")), TEXT("SuryunMonsterTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-634: the read-only reader returns the same contract in ascending EntryId order (1..100).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSuryunMonsterReaderTest,
	"LingXuJie.SuryunMonster.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSuryunMonsterReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJSuryunMonsterDef>& All = LXJSuryunMonsters::All();
	if (!TestEqual(TEXT("reader returns all 100 client rows"), All.Num(), 100))
	{
		return false;
	}
	for (int32 Index = 0; Index < 100; ++Index)
	{
		TestEqual(*FString::Printf(TEXT("row %d EntryId"), Index), All[Index].EntryId, Index + 1);
	}

	struct FAnchor
	{
		int32 EntryId;
		TArray<int32> Expected;
	};
	const TArray<FAnchor> Anchors = {
		{ 1, { 1, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0 } },
		{ 5, { 5, 1, 0, 0, 2, 0, 0, 3, 0, 0, 4, 0, 0, 5, 0, 0 } },
		{ 10, { 10, 6, 11, 0, 7, 15, 0, 9, 16, 0, 8, 12, 0, 13, 14, 31 } },
		{ 32, { 32, 36, 46, 0, 47, 100, 0, 27, 92, 0, 48, 67, 0, 37, 49, 101 } },
		{ 80, { 80, 121, 0, 0, 122, 0, 0, 119, 0, 0, 118, 128, 0, 129, 0, 0 } },
		{ 100, { 100, 132, 0, 0, 132, 0, 0, 132, 0, 0, 132, 0, 0, 132, 0, 0 } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJSuryunMonsterDef* Found = LXJSuryunMonsters::FindByEntryId(Anchor.EntryId);
		if (!TestNotNull(*FString::Printf(TEXT("EntryId %d exists"), Anchor.EntryId), Found))
		{
			continue;
		}
		LXJSuryunMonsterTest::ExpectValues(*this,
			FString::Printf(TEXT("EntryId %d"), Anchor.EntryId),
			LXJSuryunMonsterTest::FlattenDef(*Found), Anchor.Expected);
	}

	int32 Unfindable = 0;
	for (const FLXJSuryunMonsterDef& Def : All)
	{
		const FLXJSuryunMonsterDef* Found = LXJSuryunMonsters::FindByEntryId(Def.EntryId);
		if (!Found || LXJSuryunMonsterTest::FlattenDef(*Found)
				!= LXJSuryunMonsterTest::FlattenDef(Def))
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindByEntryId finds every catalog row"), Unfindable, 0);

	TestNull(TEXT("EntryId 0 is not a row"), LXJSuryunMonsters::FindByEntryId(0));
	TestNull(TEXT("EntryId 101 is not a row"), LXJSuryunMonsters::FindByEntryId(101));
	TestNull(TEXT("EntryId -1 is not a row"), LXJSuryunMonsters::FindByEntryId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
