#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJPetList.h"
#include "LXJPetListTable.h"
#include "Engine/DataTable.h"

namespace LXJPetListTest
{
	void FlattenRow(const FLXJPetListRow& Row, TArray<FString>& Out)
	{
		Out.Reset();
		Out.Add(FString::FromInt(Row.EntryId));
		Out.Add(Row.DisplayName);
		Out.Add(FString::FromInt(Row.Grade));
		Out.Add(Row.ChxName1);
		Out.Add(Row.ChxName2);
		Out.Add(Row.ChxName3);
		Out.Add(Row.DieEffect1);
		Out.Add(Row.DieEffect2);
		Out.Add(Row.DieEffect3);
	}

	void FlattenDef(const FLXJPetListDef& Def, TArray<FString>& Out)
	{
		Out.Reset();
		Out.Add(FString::FromInt(Def.EntryId));
		Out.Add(Def.DisplayName);
		Out.Add(FString::FromInt(Def.Grade));
		Out.Add(Def.ChxName1);
		Out.Add(Def.ChxName2);
		Out.Add(Def.ChxName3);
		Out.Add(Def.DieEffect1);
		Out.Add(Def.DieEffect2);
		Out.Add(Def.DieEffect3);
	}

	/** Counts the U+2605 stars inside the trailing "(\u2605...)" suffix; 0 when absent. */
	int32 StarCount(const FString& Name)
	{
		const int32 Open = Name.Find(TEXT("("), ESearchCase::CaseSensitive);
		if (Open == INDEX_NONE || !Name.EndsWith(TEXT(")")))
		{
			return 0;
		}
		int32 Stars = 0;
		for (int32 Index = Open + 1; Index < Name.Len() - 1; ++Index)
		{
			if (Name[Index] == TCHAR(0x2605))
			{
				++Stars;
			}
		}
		return Stars;
	}
}

// LXJ-637: the imported DataTable asset is the contract: the 138 client PetList.bin rows
// (row name = decimal EntryId; the 9 exposed columns only).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPetListTableTest,
	"LingXuJie.PetList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPetListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_PetList.DT_PetList"));
	if (!TestNotNull(TEXT("pet list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 138 client PetList.bin rows are present"),
		Table->GetRowMap().Num(), 138);

	struct FAnchor
	{
		const TCHAR* RowName;
		TArray<FString> Expected;
	};
	const TArray<FAnchor> Anchors = {
		{ TEXT("1"), { TEXT("1"), TEXT("\u5c0f\u5446\u5446"), TEXT("0"), TEXT("P001_A.chx"),
			TEXT("P001_B.chx"), TEXT("P001_C.chx"), TEXT("P001_A_die.beff"),
			TEXT("P001_B_die.beff"), TEXT("P001_C_die.beff") } },
		{ TEXT("2"), { TEXT("2"), TEXT("\u96f7\u65cf\u540e\u88d4"), TEXT("0"), TEXT("P002_A.chx"),
			TEXT("P002_B.chx"), TEXT("P002_C.chx"), TEXT("P002_A_die.beff"),
			TEXT("P002_B_die.beff"), TEXT("P002_C_die.beff") } },
		{ TEXT("3"), { TEXT("3"), TEXT("\u7ea2\u59ec(\u2605)"), TEXT("1"), TEXT("P003_A.chx"),
			TEXT("P003_B.chx"), TEXT("P003_C.chx"), TEXT("P003_A_die.beff"),
			TEXT("P003_B_die.beff"), TEXT("P003_C_die.beff") } },
		{ TEXT("8"), { TEXT("8"), TEXT("\u59ae\u5a1c\u732b(\u2605)"), TEXT("0"),
			TEXT("P008_A.chx"), TEXT("P008_A.chx"), TEXT("P008_A.chx"), TEXT("P008_A_die.beff"),
			TEXT("P008_B_die.beff"), TEXT("P008_C_die.beff") } },
		{ TEXT("11"), { TEXT("11"), TEXT("\u58a8\u9999\u7eb8\u5a03\u5a03"), TEXT("0"),
			TEXT("P011.chx"), TEXT("P011.chx"), TEXT("P011.chx"), TEXT("P011_die.beff"),
			TEXT("P011_die.beff"), TEXT("P011_die.beff") } },
		{ TEXT("13"), { TEXT("13"), TEXT("\u795e\u96d5(\u2605)"), TEXT("1"), TEXT("P013_C.chx"),
			TEXT("P013_B.chx"), TEXT("P013_A.chx"), TEXT("P003_A_die.beff"),
			TEXT("P003_B_die.beff"), TEXT("P003_C_die.beff") } },
		{ TEXT("16"), { TEXT("16"), TEXT("\u540a\u775b\u767d\u989d\u864e(\u2605)"), TEXT("1"),
			TEXT("P_TigerBaby.chx"), TEXT("P_Tiger.chx"), TEXT("P_WhiteTiger.chx"),
			TEXT("P003_A_die.beff"), TEXT("P003_B_die.beff"), TEXT("P003_C_die.beff") } },
		{ TEXT("96"), { TEXT("96"), TEXT("\u9752\u82f9\u679c(\u2605)"), TEXT("1"),
			TEXT("p_capple.chx"), TEXT("p_capple.chx"), TEXT("p_capple.chx"),
			TEXT("P007_A_die.beff"), TEXT("P007_B_die.beff"), TEXT("P007_C_die.beff") } },
		{ TEXT("138"), { TEXT("138"),
			TEXT("\u5927\u89d2\u7f8a(\u2605\u2605\u2605\u2605\u2605\u2605\u2605)"), TEXT("7"),
			TEXT("P027_A.chx"), TEXT("P027_A.chx"), TEXT("P027_A.chx"), TEXT("P007_A_die.beff"),
			TEXT("P007_B_die.beff"), TEXT("P007_C_die.beff") } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJPetListRow* Row = Table->FindRow<FLXJPetListRow>(
			FName(Anchor.RowName), TEXT("PetListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TArray<FString> Actual;
		LXJPetListTest::FlattenRow(*Row, Actual);
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		for (int32 Index = 0; Index < 9; ++Index)
		{
			TestEqual(*FString::Printf(TEXT("%s token[%d]"), *Tag, Index),
				Actual[Index], Anchor.Expected[Index]);
		}
	}

	int32 BadRowNames = 0;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	TSet<int32> EntryIds;
	TSet<FString> ChxColumn1;
	TSet<FString> ChxAll;
	TSet<FString> DieColumn1;
	TSet<FString> DieAll;
	TMap<FString, int32> BaseGroupCounts;
	TArray<int32> GradeCounts;
	GradeCounts.Init(0, 8);
	int32 StarsMatchGrade = 0;
	int32 MismatchRows = 0;

	// Column 0 of the CSV (the row name) must equal the decimal EntryId field on every row.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJPetListRow* Row = Table->FindRow<FLXJPetListRow>(
			Pair.Key, TEXT("PetListTableTest"), false);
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
		if (Row->Grade >= 0 && Row->Grade < 8)
		{
			++GradeCounts[Row->Grade];
		}
		if (LXJPetListTest::StarCount(Row->DisplayName) == Row->Grade)
		{
			++StarsMatchGrade;
		}
		else
		{
			++MismatchRows;
		}
		ChxColumn1.Add(Row->ChxName1);
		ChxAll.Add(Row->ChxName1);
		ChxAll.Add(Row->ChxName2);
		ChxAll.Add(Row->ChxName3);
		DieColumn1.Add(Row->DieEffect1);
		DieAll.Add(Row->DieEffect1);
		DieAll.Add(Row->DieEffect2);
		DieAll.Add(Row->DieEffect3);
		BaseGroupCounts.FindOrAdd(Row->ChxName1) += 1;
	}
	TestEqual(TEXT("row names equal the decimal EntryId on all 138 rows"), BadRowNames, 0);
	TestEqual(TEXT("EntryId has 138 distinct values"), EntryIds.Num(), 138);
	TestEqual(TEXT("EntryId minimum"), EntryIdMin, 1);
	TestEqual(TEXT("EntryId maximum"), EntryIdMax, 138);
	int32 MissingIds = 0;
	for (int32 Id = 1; Id <= 138; ++Id)
	{
		if (!EntryIds.Contains(Id))
		{
			++MissingIds;
		}
	}
	TestEqual(TEXT("EntryId is contiguous 1..138"), MissingIds, 0);
	TestEqual(TEXT("Grade 0 rows"), GradeCounts[0], 6);
	TestEqual(TEXT("Grade 1 rows"), GradeCounts[1], 18);
	TestEqual(TEXT("Grade 2 rows"), GradeCounts[2], 19);
	TestEqual(TEXT("Grade 3 rows"), GradeCounts[3], 19);
	TestEqual(TEXT("Grade 4 rows"), GradeCounts[4], 19);
	TestEqual(TEXT("Grade 5 rows"), GradeCounts[5], 19);
	TestEqual(TEXT("Grade 6 rows"), GradeCounts[6], 19);
	TestEqual(TEXT("Grade 7 rows"), GradeCounts[7], 19);
	TestEqual(TEXT("display name star count equals Grade on 137/138 rows"), StarsMatchGrade, 137);
	TestEqual(TEXT("exactly one star mismatch row"), MismatchRows, 1);
	TestEqual(TEXT("23 distinct ChxName1 values"), ChxColumn1.Num(), 23);
	TestEqual(TEXT("55 distinct .chx names across the three slots"), ChxAll.Num(), 55);
	TestEqual(TEXT("11 distinct DieEffect1 values"), DieColumn1.Num(), 11);
	TestEqual(TEXT("29 distinct *_die.beff names across the three slots"), DieAll.Num(), 29);

	int32 GroupsOfOne = 0;
	int32 GroupsOfSeven = 0;
	int32 GroupsOfEight = 0;
	for (const TPair<FString, int32>& Pair : BaseGroupCounts)
	{
		if (Pair.Value == 1)
		{
			++GroupsOfOne;
		}
		else if (Pair.Value == 7)
		{
			++GroupsOfSeven;
		}
		else if (Pair.Value == 8)
		{
			++GroupsOfEight;
		}
	}
	TestEqual(TEXT("23 column-5 (ChxName1) base groups"), BaseGroupCounts.Num(), 23);
	TestEqual(TEXT("4 base groups with 1 row"), GroupsOfOne, 4);
	TestEqual(TEXT("18 base groups with 7 rows"), GroupsOfSeven, 18);
	TestEqual(TEXT("1 base group with 8 rows"), GroupsOfEight, 1);

	TestEqual(TEXT("EntryId 1 exists"), Table->FindRow<FLXJPetListRow>(
		FName(TEXT("1")), TEXT("PetListTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("EntryId 139 is not a row"), Table->FindRow<FLXJPetListRow>(
		FName(TEXT("139")), TEXT("PetListTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("EntryId 0 is not a row"), Table->FindRow<FLXJPetListRow>(
		FName(TEXT("0")), TEXT("PetListTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-637: the read-only reader returns the same contract in ascending EntryId order (1..138).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPetListReaderTest,
	"LingXuJie.PetList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPetListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJPetListDef>& All = LXJPetLists::All();
	if (!TestEqual(TEXT("reader returns all 138 client rows"), All.Num(), 138))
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
	TestEqual(TEXT("first reader row is EntryId 1"), All[0].EntryId, 1);
	TestEqual(TEXT("last reader row is EntryId 138"), All[137].EntryId, 138);

	struct FAnchor
	{
		int32 EntryId;
		TArray<FString> Expected;
	};
	const TArray<FAnchor> Anchors = {
		{ 1, { TEXT("1"), TEXT("\u5c0f\u5446\u5446"), TEXT("0"), TEXT("P001_A.chx"),
			TEXT("P001_B.chx"), TEXT("P001_C.chx"), TEXT("P001_A_die.beff"),
			TEXT("P001_B_die.beff"), TEXT("P001_C_die.beff") } },
		{ 3, { TEXT("3"), TEXT("\u7ea2\u59ec(\u2605)"), TEXT("1"), TEXT("P003_A.chx"),
			TEXT("P003_B.chx"), TEXT("P003_C.chx"), TEXT("P003_A_die.beff"),
			TEXT("P003_B_die.beff"), TEXT("P003_C_die.beff") } },
		{ 16, { TEXT("16"), TEXT("\u540a\u775b\u767d\u989d\u864e(\u2605)"), TEXT("1"),
			TEXT("P_TigerBaby.chx"), TEXT("P_Tiger.chx"), TEXT("P_WhiteTiger.chx"),
			TEXT("P003_A_die.beff"), TEXT("P003_B_die.beff"), TEXT("P003_C_die.beff") } },
		{ 96, { TEXT("96"), TEXT("\u9752\u82f9\u679c(\u2605)"), TEXT("1"),
			TEXT("p_capple.chx"), TEXT("p_capple.chx"), TEXT("p_capple.chx"),
			TEXT("P007_A_die.beff"), TEXT("P007_B_die.beff"), TEXT("P007_C_die.beff") } },
		{ 138, { TEXT("138"),
			TEXT("\u5927\u89d2\u7f8a(\u2605\u2605\u2605\u2605\u2605\u2605\u2605)"), TEXT("7"),
			TEXT("P027_A.chx"), TEXT("P027_A.chx"), TEXT("P027_A.chx"), TEXT("P007_A_die.beff"),
			TEXT("P007_B_die.beff"), TEXT("P007_C_die.beff") } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJPetListDef* Found = LXJPetLists::FindByEntryId(Anchor.EntryId);
		if (!TestNotNull(*FString::Printf(TEXT("EntryId %d exists"), Anchor.EntryId), Found))
		{
			continue;
		}
		TArray<FString> Actual;
		LXJPetListTest::FlattenDef(*Found, Actual);
		const FString Tag = FString::Printf(TEXT("EntryId %d"), Anchor.EntryId);
		for (int32 Index = 0; Index < 9; ++Index)
		{
			TestEqual(*FString::Printf(TEXT("%s token[%d]"), *Tag, Index),
				Actual[Index], Anchor.Expected[Index]);
		}
	}

	int32 Unfindable = 0;
	for (const FLXJPetListDef& Def : All)
	{
		const FLXJPetListDef* Found = LXJPetLists::FindByEntryId(Def.EntryId);
		TArray<FString> Left;
		TArray<FString> Right;
		if (Found)
		{
			LXJPetListTest::FlattenDef(*Found, Left);
		}
		LXJPetListTest::FlattenDef(Def, Right);
		if (!Found || Left != Right)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindByEntryId finds every catalog row"), Unfindable, 0);

	TestNull(TEXT("EntryId 0 is not a row"), LXJPetLists::FindByEntryId(0));
	TestNull(TEXT("EntryId 139 is not a row"), LXJPetLists::FindByEntryId(139));
	TestNull(TEXT("EntryId -1 is not a row"), LXJPetLists::FindByEntryId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
