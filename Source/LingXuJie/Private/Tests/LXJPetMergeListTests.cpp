#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJPetMergeList.h"
#include "LXJPetMergeListTable.h"
#include "Engine/DataTable.h"

namespace LXJPetMergeListTest
{
	void FlattenRow(const FLXJPetMergeListRow& Row, TArray<FString>& Out)
	{
		Out.Reset();
		Out.Add(FString::FromInt(Row.EntryId));
		Out.Add(Row.SourceName);
		Out.Add(FString::FromInt(Row.TargetItemId));
		Out.Add(Row.TargetName);
		Out.Add(FString::FromInt(Row.Value));
	}

	void FlattenDef(const FLXJPetMergeListDef& Def, TArray<FString>& Out)
	{
		Out.Reset();
		Out.Add(FString::FromInt(Def.EntryId));
		Out.Add(Def.SourceName);
		Out.Add(FString::FromInt(Def.TargetItemId));
		Out.Add(Def.TargetName);
		Out.Add(FString::FromInt(Def.Value));
	}

	/** Parses the grade digits of a source name such as "<base>^s(<grade>성)"; 0 when absent. */
	int32 GradeOf(const FString& Name)
	{
		const int32 Open = Name.Find(TEXT("^s("), ESearchCase::CaseSensitive);
		if (Open == INDEX_NONE)
		{
			return 0;
		}
		int32 Index = Open + 3;
		int32 Grade = 0;
		int32 DigitCount = 0;
		while (Index < Name.Len() && Name[Index] >= TEXT('0') && Name[Index] <= TEXT('9'))
		{
			Grade = Grade * 10 + (Name[Index] - TEXT('0'));
			++DigitCount;
			++Index;
		}
		// The suffix after the digits is literals: U+C131 (성) followed by ')'. Written with
		// escapes so this source file stays ASCII.
		if (DigitCount == 0 || Index + 2 > Name.Len() || Name[Index] != TCHAR(0xC131)
			|| Name[Index + 1] != TEXT(')'))
		{
			return 0;
		}
		return Grade;
	}

	/** The base part of a source/target name, i.e. everything before "^s(". */
	FString BaseOf(const FString& Name)
	{
		const int32 Marker = Name.Find(TEXT("^s("), ESearchCase::CaseSensitive);
		return Marker == INDEX_NONE ? Name : Name.Left(Marker);
	}

	/** Value by the source grade: 1->9000, 2->8000, 3->7000, 4->6000, 5/6->5000; -1 otherwise. */
	int32 ExpectedValueBySourceGrade(int32 Grade)
	{
		switch (Grade)
		{
		case 1: return 9000;
		case 2: return 8000;
		case 3: return 7000;
		case 4: return 6000;
		case 5: return 5000;
		case 6: return 5000;
		default: return -1;
		}
	}
}

// LXJ-636: the imported DataTable asset is the contract: the 114 client PetMergeList.bin rows
// (row name = decimal EntryId; EntryId 3..137 with the source's own gaps + SourceName +
// TargetItemId + TargetName + Value).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPetMergeListTableTest,
	"LingXuJie.PetMergeList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPetMergeListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_PetMergeList.DT_PetMergeList"));
	if (!TestNotNull(TEXT("pet merge list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 114 client PetMergeList.bin rows are present"),
		Table->GetRowMap().Num(), 114);

	struct FAnchor
	{
		const TCHAR* RowName;
		TArray<FString> Expected;
	};
	const TArray<FAnchor> Anchors = {
		{ TEXT("3"), { TEXT("3"), TEXT("\ud64d\ub839^s(1\uc131)"), TEXT("60713"),
			TEXT("\ud64d\ub839^s(2\uc131)"), TEXT("9000") } },
		{ TEXT("4"), { TEXT("4"), TEXT("\uc640\ub8e1^s(1\uc131)"), TEXT("60714"),
			TEXT("\uc640\ub8e1^s(2\uc131)"), TEXT("9000") } },
		{ TEXT("5"), { TEXT("5"), TEXT("\ub8e8\ub8e8^s(1\uc131)"), TEXT("60715"),
			TEXT("\ub8e8\ub8e8^s(2\uc131)"), TEXT("9000") } },
		{ TEXT("8"), { TEXT("8"), TEXT("\uc5b4\ub871\uc774^s(1\uc131)"), TEXT("60718"),
			TEXT("\uc5b4\ub871\uc774^s(2\uc131)"), TEXT("9000") } },
		{ TEXT("20"), { TEXT("20"), TEXT("\ub8e8\ub8e8^s(2\uc131)"), TEXT("60727"),
			TEXT("\ub8e8\ub8e8^s(3\uc131)"), TEXT("8000") } },
		{ TEXT("50"), { TEXT("50"), TEXT("\ubbf8\uc720^s(4\uc131)"), TEXT("60757"),
			TEXT("\ubbf8\uc720^s(5\uc131)"), TEXT("6000") } },
		{ TEXT("101"), { TEXT("101"), TEXT("\uce90\ud50c^s(6\uc131)"), TEXT("62063"),
			TEXT("\uce90\ud50c^s(7\uc131)"), TEXT("5000") } },
		{ TEXT("118"), { TEXT("118"), TEXT("\uc790\ub8e1^s(1\uc131)"), TEXT("62065"),
			TEXT("\uc790\ub8e1^s(2\uc131)"), TEXT("9000") } },
		{ TEXT("130"), { TEXT("130"), TEXT("\ud3a0\ub9ac^s(6\uc131)"), TEXT("62077"),
			TEXT("\ud3a0\ub9ac^s(7\uc131)"), TEXT("5000") } },
		{ TEXT("132"), { TEXT("132"), TEXT("\uc544\ub974^s(1\uc131)"), TEXT("62079"),
			TEXT("\uc544\ub974^s(2\uc131)"), TEXT("9000") } },
		{ TEXT("137"), { TEXT("137"), TEXT("\uc544\ub974^s(6\uc131)"), TEXT("62084"),
			TEXT("\uc544\ub974^s(7\uc131)"), TEXT("5000") } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJPetMergeListRow* Row = Table->FindRow<FLXJPetMergeListRow>(
			FName(Anchor.RowName), TEXT("PetMergeListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TArray<FString> Actual;
		LXJPetMergeListTest::FlattenRow(*Row, Actual);
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		for (int32 Index = 0; Index < 5; ++Index)
		{
			TestEqual(*FString::Printf(TEXT("%s token[%d]"), *Tag, Index),
				Actual[Index], Anchor.Expected[Index]);
		}
	}

	int32 BadRowNames = 0;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	TSet<int32> EntryIds;
	TSet<int32> TargetItemIds;
	int32 TargetItemIdMin = MAX_int32;
	int32 TargetItemIdMax = 0;
	int32 BadGrades = 0;
	int32 TargetReadsNextGrade = 0;
	int32 SameBase = 0;
	int32 ValueMatchesGrade = 0;
	TMap<FString, int32> BaseCounts;
	TMap<int32, int32> ValueCounts;

	// Column 0 of the CSV (the row name) must equal the decimal EntryId field on every row.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJPetMergeListRow* Row = Table->FindRow<FLXJPetMergeListRow>(
			Pair.Key, TEXT("PetMergeListTableTest"), false);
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
		TargetItemIds.Add(Row->TargetItemId);
		TargetItemIdMin = FMath::Min(TargetItemIdMin, Row->TargetItemId);
		TargetItemIdMax = FMath::Max(TargetItemIdMax, Row->TargetItemId);

		const int32 SourceGrade = LXJPetMergeListTest::GradeOf(Row->SourceName);
		const int32 TargetGrade = LXJPetMergeListTest::GradeOf(Row->TargetName);
		if (SourceGrade < 1 || SourceGrade > 6 || TargetGrade != SourceGrade + 1)
		{
			++BadGrades;
		}
		if (TargetGrade == SourceGrade + 1)
		{
			++TargetReadsNextGrade;
		}
		if (LXJPetMergeListTest::BaseOf(Row->SourceName)
				.Equals(LXJPetMergeListTest::BaseOf(Row->TargetName), ESearchCase::CaseSensitive))
		{
			++SameBase;
		}
		if (LXJPetMergeListTest::ExpectedValueBySourceGrade(SourceGrade) == Row->Value)
		{
			++ValueMatchesGrade;
		}
		BaseCounts.FindOrAdd(LXJPetMergeListTest::BaseOf(Row->SourceName)) += 1;
		ValueCounts.FindOrAdd(Row->Value) += 1;
	}
	TestEqual(TEXT("row names equal the decimal EntryId on all 114 rows"), BadRowNames, 0);
	TestEqual(TEXT("EntryId has 114 distinct values"), EntryIds.Num(), 114);
	TestEqual(TEXT("EntryId minimum"), EntryIdMin, 3);
	TestEqual(TEXT("EntryId maximum"), EntryIdMax, 137);
	TestEqual(TEXT("TargetItemId has 114 distinct values"), TargetItemIds.Num(), 114);
	TestEqual(TEXT("TargetItemId minimum"), TargetItemIdMin, 60713);
	TestEqual(TEXT("TargetItemId maximum"), TargetItemIdMax, 62084);
	TestEqual(TEXT("source grade 1..6 with target grade = source grade + 1 on all 114 rows"),
		BadGrades, 0);
	TestEqual(TEXT("target grade equals source grade + 1 on all 114 rows"),
		TargetReadsNextGrade, 114);
	TestEqual(TEXT("source and target share the same base name on all 114 rows"), SameBase, 114);
	TestEqual(TEXT("Value equals ExpectedValueBySourceGrade on all 114 rows"),
		ValueMatchesGrade, 114);
	TestEqual(TEXT("19 distinct base names"), BaseCounts.Num(), 19);
	int32 BasesWithSixRows = 0;
	for (const TPair<FString, int32>& Pair : BaseCounts)
	{
		if (Pair.Value == 6)
		{
			++BasesWithSixRows;
		}
	}
	TestEqual(TEXT("every base name has 6 rows"), BasesWithSixRows, 19);
	TestEqual(TEXT("5 distinct Value values"), ValueCounts.Num(), 5);
	TestEqual(TEXT("Value 5000 rows"), ValueCounts.FindRef(5000), 38);
	TestEqual(TEXT("Value 6000 rows"), ValueCounts.FindRef(6000), 19);
	TestEqual(TEXT("Value 7000 rows"), ValueCounts.FindRef(7000), 19);
	TestEqual(TEXT("Value 8000 rows"), ValueCounts.FindRef(8000), 19);
	TestEqual(TEXT("Value 9000 rows"), ValueCounts.FindRef(9000), 19);

	TestEqual(TEXT("EntryId 3 exists"), Table->FindRow<FLXJPetMergeListRow>(
		FName(TEXT("3")), TEXT("PetMergeListTableTest"), false) != nullptr ? 1 : 0, 1);
	for (const TCHAR* Missing : { TEXT("1"), TEXT("2"), TEXT("9"), TEXT("11"), TEXT("12"),
		TEXT("102"), TEXT("131"), TEXT("138") })
	{
		TestEqual(*FString::Printf(TEXT("EntryId %s is not a row"), Missing),
			Table->FindRow<FLXJPetMergeListRow>(FName(Missing), TEXT("PetMergeListTableTest"),
				false) != nullptr ? 1 : 0, 0);
	}

	return true;
}

// LXJ-636: the read-only reader returns the same contract in ascending EntryId order (3..137).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPetMergeListReaderTest,
	"LingXuJie.PetMergeList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPetMergeListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJPetMergeListDef>& All = LXJPetMergeLists::All();
	if (!TestEqual(TEXT("reader returns all 114 client rows"), All.Num(), 114))
	{
		return false;
	}

	int32 OutOfOrder = 0;
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		if (All[Index - 1].EntryId >= All[Index].EntryId)
		{
			++OutOfOrder;
		}
	}
	TestEqual(TEXT("reader rows are strictly ascending by EntryId"), OutOfOrder, 0);
	TestEqual(TEXT("first reader row is EntryId 3"), All[0].EntryId, 3);
	TestEqual(TEXT("last reader row is EntryId 137"), All[113].EntryId, 137);

	struct FAnchor
	{
		int32 EntryId;
		TArray<FString> Expected;
	};
	const TArray<FAnchor> Anchors = {
		{ 3, { TEXT("3"), TEXT("\ud64d\ub839^s(1\uc131)"), TEXT("60713"),
			TEXT("\ud64d\ub839^s(2\uc131)"), TEXT("9000") } },
		{ 5, { TEXT("5"), TEXT("\ub8e8\ub8e8^s(1\uc131)"), TEXT("60715"),
			TEXT("\ub8e8\ub8e8^s(2\uc131)"), TEXT("9000") } },
		{ 20, { TEXT("20"), TEXT("\ub8e8\ub8e8^s(2\uc131)"), TEXT("60727"),
			TEXT("\ub8e8\ub8e8^s(3\uc131)"), TEXT("8000") } },
		{ 50, { TEXT("50"), TEXT("\ubbf8\uc720^s(4\uc131)"), TEXT("60757"),
			TEXT("\ubbf8\uc720^s(5\uc131)"), TEXT("6000") } },
		{ 101, { TEXT("101"), TEXT("\uce90\ud50c^s(6\uc131)"), TEXT("62063"),
			TEXT("\uce90\ud50c^s(7\uc131)"), TEXT("5000") } },
		{ 132, { TEXT("132"), TEXT("\uc544\ub974^s(1\uc131)"), TEXT("62079"),
			TEXT("\uc544\ub974^s(2\uc131)"), TEXT("9000") } },
		{ 137, { TEXT("137"), TEXT("\uc544\ub974^s(6\uc131)"), TEXT("62084"),
			TEXT("\uc544\ub974^s(7\uc131)"), TEXT("5000") } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJPetMergeListDef* Found = LXJPetMergeLists::FindByEntryId(Anchor.EntryId);
		if (!TestNotNull(*FString::Printf(TEXT("EntryId %d exists"), Anchor.EntryId), Found))
		{
			continue;
		}
		TArray<FString> Actual;
		LXJPetMergeListTest::FlattenDef(*Found, Actual);
		const FString Tag = FString::Printf(TEXT("EntryId %d"), Anchor.EntryId);
		for (int32 Index = 0; Index < 5; ++Index)
		{
			TestEqual(*FString::Printf(TEXT("%s token[%d]"), *Tag, Index),
				Actual[Index], Anchor.Expected[Index]);
		}
	}

	int32 Unfindable = 0;
	for (const FLXJPetMergeListDef& Def : All)
	{
		const FLXJPetMergeListDef* Found = LXJPetMergeLists::FindByEntryId(Def.EntryId);
		TArray<FString> Left;
		TArray<FString> Right;
		if (Found)
		{
			LXJPetMergeListTest::FlattenDef(*Found, Left);
		}
		LXJPetMergeListTest::FlattenDef(Def, Right);
		if (!Found || Left != Right)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindByEntryId finds every catalog row"), Unfindable, 0);

	TestNull(TEXT("EntryId 0 is not a row"), LXJPetMergeLists::FindByEntryId(0));
	TestNull(TEXT("EntryId 1 is not a row"), LXJPetMergeLists::FindByEntryId(1));
	TestNull(TEXT("EntryId 2 is not a row"), LXJPetMergeLists::FindByEntryId(2));
	TestNull(TEXT("EntryId 9 is not a row"), LXJPetMergeLists::FindByEntryId(9));
	TestNull(TEXT("EntryId 11 is not a row"), LXJPetMergeLists::FindByEntryId(11));
	TestNull(TEXT("EntryId 12 is not a row"), LXJPetMergeLists::FindByEntryId(12));
	TestNull(TEXT("EntryId 102 is not a row"), LXJPetMergeLists::FindByEntryId(102));
	TestNull(TEXT("EntryId 131 is not a row"), LXJPetMergeLists::FindByEntryId(131));
	TestNull(TEXT("EntryId 138 is not a row"), LXJPetMergeLists::FindByEntryId(138));
	TestNull(TEXT("EntryId -1 is not a row"), LXJPetMergeLists::FindByEntryId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
