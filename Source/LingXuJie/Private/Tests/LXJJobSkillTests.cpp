#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJJobSkill.h"
#include "LXJJobSkillTable.h"
#include "Engine/DataTable.h"

// LXJ-625: the imported DataTable asset is the contract: the 13 client Jobskill.bin data rows
// (14 tab fields: EntryId, Value1 .. Value13) keyed by the decimal EntryId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJJobSkillTableTest,
	"LingXuJie.JobSkill.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJJobSkillTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_JobSkill.DT_JobSkill"));
	if (!TestNotNull(TEXT("job skill table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 13 client Jobskill.bin data rows are present"),
		Table->GetRowMap().Num(), 13);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 Values[14];
	};
	const FAnchor Anchors[] = {
		{ TEXT("1"), { 1, 60, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("2"), { 2, 70, 0, 30, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("7"), { 7, 100, 0, 100, 0, 80, 0, 0, 20, 0, 0, 0, 0, 0 } },
		{ TEXT("10"), { 10, 100, 0, 100, 0, 100, 0, 0, 80, 0, 0, 10, 0, 0 } },
		{ TEXT("12"), { 12, 100, 0, 100, 0, 100, 0, 0, 100, 0, 0, 80, 0, 10 } },
		{ TEXT("13"), { 13, 100, 0, 100, 0, 100, 0, 0, 100, 0, 0, 90, 0, 60 } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJJobSkillRow* Row = Table->FindRow<FLXJJobSkillRow>(FName(Anchor.RowName),
			TEXT("JobSkillTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s EntryId"), *Tag), Row->EntryId, Anchor.Values[0]);
		TestEqual(*FString::Printf(TEXT("%s Value1"), *Tag), Row->Value1, Anchor.Values[1]);
		TestEqual(*FString::Printf(TEXT("%s Value2"), *Tag), Row->Value2, Anchor.Values[2]);
		TestEqual(*FString::Printf(TEXT("%s Value3"), *Tag), Row->Value3, Anchor.Values[3]);
		TestEqual(*FString::Printf(TEXT("%s Value4"), *Tag), Row->Value4, Anchor.Values[4]);
		TestEqual(*FString::Printf(TEXT("%s Value5"), *Tag), Row->Value5, Anchor.Values[5]);
		TestEqual(*FString::Printf(TEXT("%s Value6"), *Tag), Row->Value6, Anchor.Values[6]);
		TestEqual(*FString::Printf(TEXT("%s Value7"), *Tag), Row->Value7, Anchor.Values[7]);
		TestEqual(*FString::Printf(TEXT("%s Value8"), *Tag), Row->Value8, Anchor.Values[8]);
		TestEqual(*FString::Printf(TEXT("%s Value9"), *Tag), Row->Value9, Anchor.Values[9]);
		TestEqual(*FString::Printf(TEXT("%s Value10"), *Tag), Row->Value10, Anchor.Values[10]);
		TestEqual(*FString::Printf(TEXT("%s Value11"), *Tag), Row->Value11, Anchor.Values[11]);
		TestEqual(*FString::Printf(TEXT("%s Value12"), *Tag), Row->Value12, Anchor.Values[12]);
		TestEqual(*FString::Printf(TEXT("%s Value13"), *Tag), Row->Value13, Anchor.Values[13]);
	}

	int32 BadRowNames = 0;
	int32 BadRanges = 0;
	int32 NonZeroZeroColumns = 0;
	int32 NonDecreasingViolations = 0;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	TSet<int32> EntryIds;
	TSet<int32> DistinctValues[13];
	int32 Previous[14] = { 0 };
	bool bFirst = true;

	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJJobSkillRow* Row = Table->FindRow<FLXJJobSkillRow>(Pair.Key,
			TEXT("JobSkillTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->EntryId))
		{
			++BadRowNames;
		}
		const int32 Values[14] = { Row->EntryId, Row->Value1, Row->Value2, Row->Value3,
			Row->Value4, Row->Value5, Row->Value6, Row->Value7, Row->Value8, Row->Value9,
			Row->Value10, Row->Value11, Row->Value12, Row->Value13 };
		if (!bFirst)
		{
			for (int32 Column = 0; Column < 14; ++Column)
			{
				if (Values[Column] < Previous[Column])
				{
					++NonDecreasingViolations;
				}
			}
		}
		for (int32 Column = 0; Column < 14; ++Column)
		{
			Previous[Column] = Values[Column];
		}
		bFirst = false;
		for (int32 Column = 0; Column < 14; ++Column)
		{
			if (Values[Column] < 0 || Values[Column] > 100)
			{
				++BadRanges;
			}
		}
		for (int32 Field = 1; Field <= 13; ++Field)
		{
			if (Field == 2 || Field == 4 || Field == 6 || Field == 7 || Field == 9
				|| Field == 10 || Field == 12)
			{
				if (Values[Field] != 0)
				{
					++NonZeroZeroColumns;
				}
			}
		}
		EntryIds.Add(Row->EntryId);
		EntryIdMin = FMath::Min(EntryIdMin, Row->EntryId);
		EntryIdMax = FMath::Max(EntryIdMax, Row->EntryId);
		for (int32 Column = 1; Column < 14; ++Column)
		{
			DistinctValues[Column - 1].Add(Values[Column]);
		}
	}

	TestEqual(TEXT("every row name is the decimal EntryId"), BadRowNames, 0);
	TestEqual(TEXT("13 distinct EntryIds"), EntryIds.Num(), 13);
	TestEqual(TEXT("EntryId min"), EntryIdMin, 1);
	TestEqual(TEXT("EntryId max"), EntryIdMax, 13);
	TestEqual(TEXT("all 14 columns are integers 0..100"), BadRanges, 0);
	TestEqual(TEXT("columns 2,4,6,7,9,10,12 are zero on all 13 rows"), NonZeroZeroColumns, 0);
	TestEqual(TEXT("all 14 columns are nondecreasing by EntryId"), NonDecreasingViolations, 0);
	TestEqual(TEXT("5 distinct Value1 values"), DistinctValues[0].Num(), 5);
	TestEqual(TEXT("7 distinct Value3 values"), DistinctValues[2].Num(), 7);
	TestEqual(TEXT("7 distinct Value5 values"), DistinctValues[4].Num(), 7);
	TestEqual(TEXT("7 distinct Value8 values"), DistinctValues[7].Num(), 7);
	TestEqual(TEXT("5 distinct Value11 values"), DistinctValues[10].Num(), 5);
	TestEqual(TEXT("3 distinct Value13 values"), DistinctValues[12].Num(), 3);
	TestTrue(TEXT("Value1 values are 60/70/80/90/100"),
		DistinctValues[0].Contains(60) && DistinctValues[0].Contains(70)
		&& DistinctValues[0].Contains(80) && DistinctValues[0].Contains(90)
		&& DistinctValues[0].Contains(100));
	TestTrue(TEXT("Value13 values are 0/10/60"),
		DistinctValues[12].Contains(0) && DistinctValues[12].Contains(10)
		&& DistinctValues[12].Contains(60));
	return true;
}

// LXJ-625: the C++ reader is filled from DT_JobSkill, keeps a deterministic EntryId ascending
// order and exposes FindByEntryId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJJobSkillReaderTest,
	"LingXuJie.JobSkill.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJJobSkillReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 13 rows"), LXJJobSkill::All().Num(), 13);
	if (LXJJobSkill::All().Num() == 13)
	{
		const FLXJJobSkillDef& First = LXJJobSkill::All()[0];
		TestEqual(TEXT("first row is EntryId 1"), First.EntryId, 1);
		TestEqual(TEXT("first row Value1"), First.Value1, 60);
		TestEqual(TEXT("first row Value3"), First.Value3, 0);
		TestEqual(TEXT("first row Value13"), First.Value13, 0);
		const FLXJJobSkillDef& Last = LXJJobSkill::All()[12];
		TestEqual(TEXT("last row is EntryId 13"), Last.EntryId, 13);
		TestEqual(TEXT("last row Value1"), Last.Value1, 100);
		TestEqual(TEXT("last row Value3"), Last.Value3, 100);
		TestEqual(TEXT("last row Value8"), Last.Value8, 100);
		TestEqual(TEXT("last row Value11"), Last.Value11, 90);
		TestEqual(TEXT("last row Value13"), Last.Value13, 60);

		bool bAscending = true;
		bool bLookupsMatch = true;
		for (int32 Index = 0; Index < LXJJobSkill::All().Num(); ++Index)
		{
			const FLXJJobSkillDef& Def = LXJJobSkill::All()[Index];
			if (Def.EntryId != Index + 1)
			{
				bAscending = false;
			}
			if (LXJJobSkill::FindByEntryId(Def.EntryId) != &Def)
			{
				bLookupsMatch = false;
			}
		}
		TestTrue(TEXT("All() is sorted by EntryId 1..13 ascending"), bAscending);
		TestTrue(TEXT("FindByEntryId returns every row of All()"), bLookupsMatch);
	}
	const FLXJJobSkillDef* Hit = LXJJobSkill::FindByEntryId(7);
	if (TestNotNull(TEXT("FindByEntryId(7) hits"), Hit))
	{
		TestEqual(TEXT("7 Value3"), Hit->Value3, 100);
		TestEqual(TEXT("7 Value5"), Hit->Value5, 80);
		TestEqual(TEXT("7 Value8"), Hit->Value8, 20);
	}
	const FLXJJobSkillDef* HitTen = LXJJobSkill::FindByEntryId(10);
	if (TestNotNull(TEXT("FindByEntryId(10) hits"), HitTen))
	{
		TestEqual(TEXT("10 Value3"), HitTen->Value3, 100);
		TestEqual(TEXT("10 Value11"), HitTen->Value11, 10);
		TestEqual(TEXT("10 Value13"), HitTen->Value13, 0);
	}
	TestNull(TEXT("FindByEntryId(0) misses"), LXJJobSkill::FindByEntryId(0));
	TestNull(TEXT("FindByEntryId(14) misses"), LXJJobSkill::FindByEntryId(14));
	return true;
}

#endif
