#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJCharMakeList.h"
#include "LXJCharMakeListTable.h"
#include "LXJPhysiqueHairList.h"
#include "LXJPhysiqueHairListTable.h"
#include "Engine/DataTable.h"

// LXJ-648: the imported DataTable assets are the contract. FaceList_M/W and HairList_M/W are
// 8-entry model lists (declared count '8' on line 1, then 8 .MOD tokens; case preserved).
// PhysiqueHairList is 193 lines of (0/1, 5-digit id); 98 rows then 95 rows, 104 distinct ids,
// every id in DT_Item. Row name = decimal 0-based EntryIndex. Column names are candidate
// labels, not interpreted.

namespace
{
	struct FLXJ648CharMakeListExpectation
	{
		const TCHAR* TablePath;
		const TCHAR* Label;
		const TCHAR* const* Entries;
		int32 EntryCount;
		int32 LengthMin;
		int32 LengthMax;
	};

	bool Lxj648CheckCharMakeListTable(
		FAutomationTestBase& Test,
		const FLXJ648CharMakeListExpectation& Expectation)
	{
		UDataTable* Table = LoadObject<UDataTable>(nullptr, Expectation.TablePath);
		if (!Test.TestNotNull(*FString::Printf(TEXT("%s loads"), Expectation.Label), Table))
		{
			return false;
		}
		Test.TestEqual(*FString::Printf(TEXT("%s row count"), Expectation.Label),
			Table->GetRowMap().Num(), Expectation.EntryCount);

		for (int32 Index = 0; Index < Expectation.EntryCount; ++Index)
		{
			const FString RowName = FString::FromInt(Index);
			const FLXJCharMakeListRow* Row = Table->FindRow<FLXJCharMakeListRow>(
				FName(*RowName), TEXT("LXJCharMakeListTableTest"), false);
			if (Test.TestNotNull(
				*FString::Printf(TEXT("%s row %d exists"), Expectation.Label, Index), Row))
			{
				Test.TestEqual(*FString::Printf(TEXT("%s row %d EntryIndex"), Expectation.Label, Index),
					Row->EntryIndex, Index);
				Test.TestTrue(*FString::Printf(TEXT("%s row %d ModFile verbatim '%s'"),
					Expectation.Label, Index, Expectation.Entries[Index]),
					Row->ModFile.Equals(FString(Expectation.Entries[Index]), ESearchCase::CaseSensitive));
				const FString Suffix = Row->ModFile.Mid(Row->ModFile.Len() - 4);
				Test.TestTrue(*FString::Printf(TEXT("%s row %d ModFile ends with .MOD"), Expectation.Label, Index),
					Suffix.Equals(TEXT(".MOD"), ESearchCase::CaseSensitive));
			}
		}

		int32 BadRowNames = 0;
		int32 MinIndex = MAX_int32;
		int32 MaxIndex = MIN_int32;
		TSet<int32> Indices;
		TSet<FString> DistinctFiles;
		int32 LengthMin = MAX_int32;
		int32 LengthMax = MIN_int32;
		// Column 0 of the CSV (the row name) must equal the decimal EntryIndex on every row, with
		// the canonical decimal spelling preserved. FString == / FName comparisons ignore case,
		// so exact comparisons are made explicitly with ESearchCase::CaseSensitive.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJCharMakeListRow* Row = Table->FindRow<FLXJCharMakeListRow>(
				Pair.Key, TEXT("LXJCharMakeListTableTest"), false);
			if (!Row)
			{
				continue;
			}
			const FString ExpectedName = FString::FromInt(Row->EntryIndex);
			if (!Pair.Key.ToString().Equals(ExpectedName, ESearchCase::CaseSensitive))
			{
				++BadRowNames;
			}
			Indices.Add(Row->EntryIndex);
			MinIndex = FMath::Min(MinIndex, Row->EntryIndex);
			MaxIndex = FMath::Max(MaxIndex, Row->EntryIndex);
			LengthMin = FMath::Min(LengthMin, Row->ModFile.Len());
			LengthMax = FMath::Max(LengthMax, Row->ModFile.Len());
			bool bSeen = false;
			for (const FString& Seen : DistinctFiles)
			{
				if (Seen.Equals(Row->ModFile, ESearchCase::CaseSensitive))
				{
					bSeen = true;
					break;
				}
			}
			if (!bSeen)
			{
				DistinctFiles.Add(Row->ModFile);
			}
		}
		Test.TestEqual(*FString::Printf(TEXT("%s row names equal decimal EntryIndex"), Expectation.Label),
			BadRowNames, 0);
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex distinct count"), Expectation.Label),
			Indices.Num(), Expectation.EntryCount);
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex minimum"), Expectation.Label), MinIndex, 0);
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex maximum"), Expectation.Label),
			MaxIndex, Expectation.EntryCount - 1);
		Test.TestEqual(*FString::Printf(TEXT("%s ModFile distinct count"), Expectation.Label),
			DistinctFiles.Num(), Expectation.EntryCount);
		Test.TestEqual(*FString::Printf(TEXT("%s shortest ModFile length"), Expectation.Label),
			LengthMin, Expectation.LengthMin);
		Test.TestEqual(*FString::Printf(TEXT("%s longest ModFile length"), Expectation.Label),
			LengthMax, Expectation.LengthMax);
		Test.TestNull(*FString::Printf(TEXT("%s row %d is absent"), Expectation.Label, Expectation.EntryCount),
			Table->FindRow<FLXJCharMakeListRow>(FName(*FString::FromInt(Expectation.EntryCount)),
				TEXT("LXJCharMakeListTableTest"), false));
		Test.TestNull(*FString::Printf(TEXT("%s non-numeric row name is absent"), Expectation.Label),
			Table->FindRow<FLXJCharMakeListRow>(FName(TEXT("abc")),
				TEXT("LXJCharMakeListTableTest"), false));
		return true;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCharMakeListTableTest, "LingXuJie.CharMakeList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCharMakeListTableTest::RunTest(const FString& Parameters)
{
	const TCHAR* const FaceMale[] = {
		TEXT("M_face01.MOD"), TEXT("M_face02.MOD"), TEXT("M_face03.MOD"), TEXT("M_face04.MOD"),
		TEXT("M_face05.MOD"), TEXT("M_face06.MOD"), TEXT("M_face07.MOD"), TEXT("M_face08.MOD"),
	};
	const TCHAR* const FaceFemale[] = {
		TEXT("W_face01.MOD"), TEXT("W_face02.MOD"), TEXT("W_face03.MOD"), TEXT("W_face04.MOD"),
		TEXT("W_face05.MOD"), TEXT("W_face06.MOD"), TEXT("W_face07.MOD"), TEXT("W_face08.MOD"),
	};
	const TCHAR* const HairMale[] = {
		TEXT("M_hair01.MOD"), TEXT("M_Hair02.MOD"), TEXT("M_Hair03.MOD"), TEXT("M_Hair04.MOD"),
		TEXT("M_Hair05.MOD"), TEXT("M_Hair_11.MOD"), TEXT("M_Hair_12.MOD"), TEXT("M_Hair_13.MOD"),
	};
	const TCHAR* const HairFemale[] = {
		TEXT("w_hair01.MOD"), TEXT("W_hair02.MOD"), TEXT("W_hair03.MOD"), TEXT("w_hair04.MOD"),
		TEXT("W_hair05.MOD"), TEXT("W_hair_11.MOD"), TEXT("W_hair_12.MOD"), TEXT("W_hair_13.MOD"),
	};
	const FLXJ648CharMakeListExpectation Expectations[] = {
		{ TEXT("/Game/Data/DT_FaceListM.DT_FaceListM"), TEXT("FaceListM"), FaceMale, 8, 12, 12 },
		{ TEXT("/Game/Data/DT_FaceListW.DT_FaceListW"), TEXT("FaceListW"), FaceFemale, 8, 12, 12 },
		{ TEXT("/Game/Data/DT_HairListM.DT_HairListM"), TEXT("HairListM"), HairMale, 8, 12, 13 },
		{ TEXT("/Game/Data/DT_HairListW.DT_HairListW"), TEXT("HairListW"), HairFemale, 8, 12, 13 },
	};
	for (const FLXJ648CharMakeListExpectation& Expectation : Expectations)
	{
		Lxj648CheckCharMakeListTable(*this, Expectation);
	}
	return true;
}

// LXJ-648: the read-only reader returns the same contract in ascending EntryIndex order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCharMakeListReaderTest, "LingXuJie.CharMakeList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

namespace
{
	bool Lxj648CheckCharMakeListReader(
		FAutomationTestBase& Test,
		ELXJCharMakeListKind Kind,
		const TCHAR* Label,
		const TCHAR* const* Entries)
	{
		const TArray<FLXJCharMakeListDef>& All = LXJCharMakeLists::All(Kind);
		if (!Test.TestEqual(*FString::Printf(TEXT("%s reader returns all 8 client rows"), Label),
			All.Num(), 8))
		{
			return false;
		}
		for (int32 Index = 0; Index < All.Num(); ++Index)
		{
			Test.TestEqual(*FString::Printf(TEXT("%s row %d EntryIndex"), Label, Index),
				All[Index].EntryIndex, Index);
			Test.TestTrue(*FString::Printf(TEXT("%s row %d ModFile verbatim"), Label, Index),
				All[Index].ModFile.Equals(FString(Entries[Index]), ESearchCase::CaseSensitive));
			const FLXJCharMakeListDef* Found = LXJCharMakeLists::FindByIndex(Kind, Index);
			if (Test.TestNotNull(*FString::Printf(TEXT("%s FindByIndex(%d)"), Label, Index), Found))
			{
				Test.TestEqual(*FString::Printf(TEXT("%s FindByIndex(%d) EntryIndex"), Label, Index),
					Found->EntryIndex, Index);
				Test.TestTrue(*FString::Printf(TEXT("%s FindByIndex(%d) ModFile"), Label, Index),
					Found->ModFile.Equals(All[Index].ModFile, ESearchCase::CaseSensitive));
			}
		}
		Test.TestNull(*FString::Printf(TEXT("%s EntryIndex -1 is not a row"), Label),
			LXJCharMakeLists::FindByIndex(Kind, -1));
		Test.TestNull(*FString::Printf(TEXT("%s EntryIndex 8 is not a row"), Label),
			LXJCharMakeLists::FindByIndex(Kind, 8));
		return true;
	}
}

bool FLXJCharMakeListReaderTest::RunTest(const FString& Parameters)
{
	const TCHAR* const FaceMale[] = {
		TEXT("M_face01.MOD"), TEXT("M_face02.MOD"), TEXT("M_face03.MOD"), TEXT("M_face04.MOD"),
		TEXT("M_face05.MOD"), TEXT("M_face06.MOD"), TEXT("M_face07.MOD"), TEXT("M_face08.MOD"),
	};
	const TCHAR* const FaceFemale[] = {
		TEXT("W_face01.MOD"), TEXT("W_face02.MOD"), TEXT("W_face03.MOD"), TEXT("W_face04.MOD"),
		TEXT("W_face05.MOD"), TEXT("W_face06.MOD"), TEXT("W_face07.MOD"), TEXT("W_face08.MOD"),
	};
	const TCHAR* const HairMale[] = {
		TEXT("M_hair01.MOD"), TEXT("M_Hair02.MOD"), TEXT("M_Hair03.MOD"), TEXT("M_Hair04.MOD"),
		TEXT("M_Hair05.MOD"), TEXT("M_Hair_11.MOD"), TEXT("M_Hair_12.MOD"), TEXT("M_Hair_13.MOD"),
	};
	const TCHAR* const HairFemale[] = {
		TEXT("w_hair01.MOD"), TEXT("W_hair02.MOD"), TEXT("W_hair03.MOD"), TEXT("w_hair04.MOD"),
		TEXT("W_hair05.MOD"), TEXT("W_hair_11.MOD"), TEXT("W_hair_12.MOD"), TEXT("W_hair_13.MOD"),
	};
	Lxj648CheckCharMakeListReader(*this, ELXJCharMakeListKind::FaceMale, TEXT("face male"), FaceMale);
	Lxj648CheckCharMakeListReader(*this, ELXJCharMakeListKind::FaceFemale, TEXT("face female"), FaceFemale);
	Lxj648CheckCharMakeListReader(*this, ELXJCharMakeListKind::HairMale, TEXT("hair male"), HairMale);
	Lxj648CheckCharMakeListReader(*this, ELXJCharMakeListKind::HairFemale, TEXT("hair female"), HairFemale);
	TestEqual(TEXT("an unknown char-make kind returns an empty catalog"),
		LXJCharMakeLists::All(static_cast<ELXJCharMakeListKind>(99)).Num(), 0);
	TestNull(TEXT("an unknown char-make kind finds no row"),
		LXJCharMakeLists::FindByIndex(static_cast<ELXJCharMakeListKind>(99), 0));
	return true;
}

// LXJ-648: PhysiqueHairList.bin -> DT_PhysiqueHairList (193 rows x 2 source tokens).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPhysiqueHairListTableTest, "LingXuJie.PhysiqueHairList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPhysiqueHairListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_PhysiqueHairList.DT_PhysiqueHairList"));
	if (!TestNotNull(TEXT("physique hair list table loads"), Table))
	{
		return false;
	}
	UDataTable* ItemTable = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Item.DT_Item"));
	if (!TestNotNull(TEXT("item table loads"), ItemTable))
	{
		return false;
	}
	TestEqual(TEXT("all 193 client PhysiqueHairList.bin rows are present"), Table->GetRowMap().Num(), 193);

	struct FAnchor
	{
		int32 EntryIndex;
		int32 Gender;
		int32 ItemId;
	};
	const FAnchor Anchors[] = {
		{ 0, 0, 51178 }, { 1, 0, 51180 }, { 97, 0, 65334 },
		{ 98, 1, 51180 }, { 99, 1, 59510 }, { 192, 1, 65334 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FString RowName = FString::FromInt(Anchor.EntryIndex);
		const FLXJPhysiqueHairListRow* Row = Table->FindRow<FLXJPhysiqueHairListRow>(
			FName(*RowName), TEXT("LXJPhysiqueHairListTableTest"), false);
		if (TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.EntryIndex), Row))
		{
			TestEqual(*FString::Printf(TEXT("row %d EntryIndex"), Anchor.EntryIndex),
				Row->EntryIndex, Anchor.EntryIndex);
			TestEqual(*FString::Printf(TEXT("row %d Gender"), Anchor.EntryIndex),
				Row->Gender, Anchor.Gender);
			TestEqual(*FString::Printf(TEXT("row %d ItemId"), Anchor.EntryIndex),
				Row->ItemId, Anchor.ItemId);
		}
	}

	int32 BadRowNames = 0;
	int32 GapViolations = 0;
	int32 GenderBlockViolations = 0;
	int32 ShortIdViolations = 0;
	int32 MissingItemHits = 0;
	int32 DuplicatePairCount = 0;
	int32 MinItemId = MAX_int32;
	int32 MaxItemId = MIN_int32;
	TMap<int32, int32> GenderCounts;
	TSet<FString> Pairs;
	TSet<int32> DistinctItemIds;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJPhysiqueHairListRow* Row = Table->FindRow<FLXJPhysiqueHairListRow>(
			Pair.Key, TEXT("LXJPhysiqueHairListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		const FString ExpectedName = FString::FromInt(Row->EntryIndex);
		if (!Pair.Key.ToString().Equals(ExpectedName, ESearchCase::CaseSensitive))
		{
			++BadRowNames;
		}
		if (Row->EntryIndex < 0 || Row->EntryIndex > 192)
		{
			++GapViolations;
		}
		if ((Row->EntryIndex <= 97 && Row->Gender != 0) || (Row->EntryIndex >= 98 && Row->Gender != 1))
		{
			++GenderBlockViolations;
		}
		GenderCounts.FindOrAdd(Row->Gender)++;
		ShortIdViolations += FString::FromInt(Row->ItemId).Len() == 5 ? 0 : 1;
		MinItemId = FMath::Min(MinItemId, Row->ItemId);
		MaxItemId = FMath::Max(MaxItemId, Row->ItemId);
		DistinctItemIds.Add(Row->ItemId);
		const FString PairKey = FString::Printf(TEXT("%d:%d"), Row->Gender, Row->ItemId);
		if (Pairs.Contains(PairKey))
		{
			++DuplicatePairCount;
		}
		Pairs.Add(PairKey);
		if (!ItemTable->GetRowMap().Contains(FName(*FString::FromInt(Row->ItemId))))
		{
			++MissingItemHits;
		}
	}
	TestEqual(TEXT("row names equal decimal EntryIndex"), BadRowNames, 0);
	TestEqual(TEXT("EntryIndex values are within 0..192"), GapViolations, 0);
	TestEqual(TEXT("Gender is 0 on entries 0..97 and 1 on entries 98..192"), GenderBlockViolations, 0);
	TestEqual(TEXT("Gender 0 count"), GenderCounts.FindRef(0), 98);
	TestEqual(TEXT("Gender 1 count"), GenderCounts.FindRef(1), 95);
	TestEqual(TEXT("all 193 ItemId values are 5-digit"), ShortIdViolations, 0);
	TestEqual(TEXT("distinct ItemId count"), DistinctItemIds.Num(), 104);
	TestEqual(TEXT("ItemId minimum"), MinItemId, 51178);
	TestEqual(TEXT("ItemId maximum"), MaxItemId, 65334);
	TestEqual(TEXT("all 193 ItemId values exist in DT_Item"), MissingItemHits, 0);
	TestEqual(TEXT("no duplicate (Gender, ItemId) pair"), DuplicatePairCount, 0);
	TestNull(TEXT("row 193 is absent"), Table->FindRow<FLXJPhysiqueHairListRow>(
		FName(TEXT("193")), TEXT("LXJPhysiqueHairListTableTest"), false));
	TestNull(TEXT("non-numeric row name is absent"), Table->FindRow<FLXJPhysiqueHairListRow>(
		FName(TEXT("abc")), TEXT("LXJPhysiqueHairListTableTest"), false));
	return true;
}

// LXJ-648: the read-only reader returns the same contract in ascending EntryIndex order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPhysiqueHairListReaderTest, "LingXuJie.PhysiqueHairList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPhysiqueHairListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJPhysiqueHairListDef>& All = LXJPhysiqueHairLists::All();
	if (!TestEqual(TEXT("reader returns all 193 client rows"), All.Num(), 193))
	{
		return false;
	}
	int32 OrderViolations = 0;
	int32 GapViolations = 0;
	int32 Unfindable = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		if (All[Index].EntryIndex != Index)
		{
			++GapViolations;
		}
		if (Index > 0 && All[Index - 1].EntryIndex >= All[Index].EntryIndex)
		{
			++OrderViolations;
		}
		const FLXJPhysiqueHairListDef* Found = LXJPhysiqueHairLists::FindByIndex(Index);
		if (!Found || Found->EntryIndex != Index || Found->Gender != All[Index].Gender ||
			Found->ItemId != All[Index].ItemId)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("EntryIndex values are consecutive from 0"), GapViolations, 0);
	TestEqual(TEXT("rows are in strictly ascending EntryIndex order"), OrderViolations, 0);
	TestEqual(TEXT("FindByIndex finds every catalog row"), Unfindable, 0);
	TestEqual(TEXT("first row ItemId"), All[0].ItemId, 51178);
	TestEqual(TEXT("last row EntryIndex"), All[192].EntryIndex, 192);
	TestEqual(TEXT("last row Gender"), All[192].Gender, 1);
	TestEqual(TEXT("last row ItemId"), All[192].ItemId, 65334);
	TestNull(TEXT("EntryIndex -1 is not a row"), LXJPhysiqueHairLists::FindByIndex(-1));
	TestNull(TEXT("EntryIndex 193 is not a row"), LXJPhysiqueHairLists::FindByIndex(193));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
