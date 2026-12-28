#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJAvatarEquip.h"
#include "LXJAvatarEquipTable.h"
#include "Engine/DataTable.h"

namespace LXJAvatarEquipTest
{
	void FlattenRow(const FLXJAvatarEquipRow& Row, TArray<FString>& Out)
	{
		Out.Reset();
		Out.Add(FString::FromInt(Row.ItemId));
		Out.Add(FString::FromInt(Row.Value1));
		Out.Add(FString::FromInt(Row.Value2));
		Out.Add(FString::FromInt(Row.Value3));
		Out.Add(FString::FromInt(Row.Value4));
		Out.Add(FString::FromInt(Row.Value5));
		Out.Add(FString::FromInt(Row.Value6));
		Out.Add(FString::FromInt(Row.Value7));
		Out.Add(FString::FromInt(Row.Value8));
		Out.Add(FString::FromInt(Row.Value9));
		Out.Add(FString::FromInt(Row.Value10));
		Out.Add(FString::FromInt(Row.Value11));
		Out.Add(FString::FromInt(Row.Value12));
		Out.Add(FString::FromInt(Row.Value13));
		Out.Add(FString::FromInt(Row.Value14));
		Out.Add(FString::FromInt(Row.Value15));
		Out.Add(FString::FromInt(Row.Value16));
		Out.Add(FString::FromInt(Row.Value17));
		Out.Add(FString::FromInt(Row.Value18));
		Out.Add(FString::FromInt(Row.Value19));
		Out.Add(FString::FromInt(Row.Value20));
		Out.Add(FString::FromInt(Row.Value21));
		Out.Add(FString::FromInt(Row.Value22));
		Out.Add(FString::FromInt(Row.Value23));
		Out.Add(FString::FromInt(Row.Value24));
		Out.Add(FString::FromInt(Row.Value25));
	}

	void FlattenDef(const FLXJAvatarEquipDef& Def, TArray<FString>& Out)
	{
		Out.Reset();
		Out.Add(FString::FromInt(Def.ItemId));
		Out.Add(FString::FromInt(Def.Value1));
		Out.Add(FString::FromInt(Def.Value2));
		Out.Add(FString::FromInt(Def.Value3));
		Out.Add(FString::FromInt(Def.Value4));
		Out.Add(FString::FromInt(Def.Value5));
		Out.Add(FString::FromInt(Def.Value6));
		Out.Add(FString::FromInt(Def.Value7));
		Out.Add(FString::FromInt(Def.Value8));
		Out.Add(FString::FromInt(Def.Value9));
		Out.Add(FString::FromInt(Def.Value10));
		Out.Add(FString::FromInt(Def.Value11));
		Out.Add(FString::FromInt(Def.Value12));
		Out.Add(FString::FromInt(Def.Value13));
		Out.Add(FString::FromInt(Def.Value14));
		Out.Add(FString::FromInt(Def.Value15));
		Out.Add(FString::FromInt(Def.Value16));
		Out.Add(FString::FromInt(Def.Value17));
		Out.Add(FString::FromInt(Def.Value18));
		Out.Add(FString::FromInt(Def.Value19));
		Out.Add(FString::FromInt(Def.Value20));
		Out.Add(FString::FromInt(Def.Value21));
		Out.Add(FString::FromInt(Def.Value22));
		Out.Add(FString::FromInt(Def.Value23));
		Out.Add(FString::FromInt(Def.Value24));
		Out.Add(FString::FromInt(Def.Value25));
	}
}

// LXJ-638: the imported DataTable asset is the contract: the 1745 client AvatarEquip.bin rows
// (row name = decimal ItemId; all 26 literal integer columns).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJAvatarEquipTableTest,
	"LingXuJie.AvatarEquip.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJAvatarEquipTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_AvatarEquip.DT_AvatarEquip"));
	if (!TestNotNull(TEXT("avatar equip table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 1745 client AvatarEquip.bin rows are present"),
		Table->GetRowMap().Num(), 1745);

	struct FAnchor
	{
		const TCHAR* RowName;
		const TCHAR* Expected[26];
	};
	const TArray<FAnchor> Anchors = {
		{ TEXT("51107"), { TEXT("51107"), TEXT("2"), TEXT("17"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("0"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ TEXT("51178"), { TEXT("51178"), TEXT("2"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("3"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ TEXT("51184"), { TEXT("51184"), TEXT("0"), TEXT("6"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("0"), TEXT("0"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ TEXT("51185"), { TEXT("51185"), TEXT("1"), TEXT("6"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("0"), TEXT("0"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ TEXT("52258"), { TEXT("52258"), TEXT("2"), TEXT("8"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ TEXT("61246"), { TEXT("61246"), TEXT("2"), TEXT("6"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("0"), TEXT("0"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ TEXT("63344"), { TEXT("63344"), TEXT("2"), TEXT("3"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("0"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ TEXT("65334"), { TEXT("65334"), TEXT("2"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("0"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJAvatarEquipRow* Row = Table->FindRow<FLXJAvatarEquipRow>(
			FName(Anchor.RowName), TEXT("AvatarEquipTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TArray<FString> Actual;
		LXJAvatarEquipTest::FlattenRow(*Row, Actual);
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		for (int32 Index = 0; Index < 26; ++Index)
		{
			TestEqual(*FString::Printf(TEXT("%s token[%d]"), *Tag, Index),
				Actual[Index], FString(Anchor.Expected[Index]));
		}
	}

	int32 BadRowNames = 0;
	int32 ItemIdMin = MAX_int32;
	int32 ItemIdMax = 0;
	TSet<int32> ItemIds;
	TSet<int32> Value2Distinct;
	TArray<int32> Value1Counts;
	Value1Counts.Init(0, 3);
	TMap<int32, int32> Value15Counts;
	TArray<int32> ZeroValue5Ids;
	TSet<int32> Value15Is3Ids;
	int32 ConstantOnes11 = 0;
	int32 ConstantOnes12 = 0;
	int32 ConstantOnes13 = 0;

	// Column 0 of the CSV (the row name) must equal the decimal ItemId field on every row.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJAvatarEquipRow* Row = Table->FindRow<FLXJAvatarEquipRow>(
			Pair.Key, TEXT("AvatarEquipTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (!Pair.Key.ToString().Equals(FString::FromInt(Row->ItemId), ESearchCase::CaseSensitive))
		{
			++BadRowNames;
		}
		ItemIds.Add(Row->ItemId);
		ItemIdMin = FMath::Min(ItemIdMin, Row->ItemId);
		ItemIdMax = FMath::Max(ItemIdMax, Row->ItemId);
		if (Row->Value1 >= 0 && Row->Value1 < 3)
		{
			++Value1Counts[Row->Value1];
		}
		Value2Distinct.Add(Row->Value2);
		Value15Counts.FindOrAdd(Row->Value15) += 1;
		if (Row->Value5 == 0)
		{
			ZeroValue5Ids.Add(Row->ItemId);
		}
		if (Row->Value15 == 3)
		{
			Value15Is3Ids.Add(Row->ItemId);
		}
		if (Row->Value11 == 1)
		{
			++ConstantOnes11;
		}
		if (Row->Value12 == 1)
		{
			++ConstantOnes12;
		}
		if (Row->Value13 == 1)
		{
			++ConstantOnes13;
		}
	}
	TestEqual(TEXT("row names equal the decimal ItemId on all 1745 rows"), BadRowNames, 0);
	TestEqual(TEXT("ItemId has 1745 distinct values"), ItemIds.Num(), 1745);
	TestEqual(TEXT("ItemId minimum"), ItemIdMin, 51107);
	TestEqual(TEXT("ItemId maximum"), ItemIdMax, 65334);
	TestEqual(TEXT("Value1 == 0 rows"), Value1Counts[0], 47);
	TestEqual(TEXT("Value1 == 1 rows"), Value1Counts[1], 47);
	TestEqual(TEXT("Value1 == 2 rows"), Value1Counts[2], 1651);
	TestEqual(TEXT("Value2 has 16 distinct values"), Value2Distinct.Num(), 16);
	TestEqual(TEXT("Value15 == 0 rows"), Value15Counts.FindRef(0), 356);
	TestEqual(TEXT("Value15 == 1 rows"), Value15Counts.FindRef(1), 1383);
	TestEqual(TEXT("Value15 == 3 rows"), Value15Counts.FindRef(3), 6);
	TestEqual(TEXT("Value11 is 1 on all 1745 rows"), ConstantOnes11, 1745);
	TestEqual(TEXT("Value12 is 1 on all 1745 rows"), ConstantOnes12, 1745);
	TestEqual(TEXT("Value13 is 1 on all 1745 rows"), ConstantOnes13, 1745);
	TestEqual(TEXT("exactly one row has Value5 == 0"), ZeroValue5Ids.Num(), 1);
	if (ZeroValue5Ids.Num() == 1)
	{
		TestEqual(TEXT("the Value5 == 0 row is 65173"), ZeroValue5Ids[0], 65173);
	}
	const TArray<int32> ExpectedTripleIds = { 51178, 59617, 61326, 61366, 61370, 61444 };
	for (const int32 Id : ExpectedTripleIds)
	{
		TestTrue(*FString::Printf(TEXT("row %d is a Value15 == 3 row"), Id),
			Value15Is3Ids.Contains(Id));
	}

	TestEqual(TEXT("ItemId 51107 exists"), Table->FindRow<FLXJAvatarEquipRow>(
		FName(TEXT("51107")), TEXT("AvatarEquipTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("ItemId 65334 exists"), Table->FindRow<FLXJAvatarEquipRow>(
		FName(TEXT("65334")), TEXT("AvatarEquipTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("ItemId 51106 is not a row"), Table->FindRow<FLXJAvatarEquipRow>(
		FName(TEXT("51106")), TEXT("AvatarEquipTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("ItemId 65335 is not a row"), Table->FindRow<FLXJAvatarEquipRow>(
		FName(TEXT("65335")), TEXT("AvatarEquipTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-638: the read-only reader returns the same contract in ascending ItemId order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJAvatarEquipReaderTest,
	"LingXuJie.AvatarEquip.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJAvatarEquipReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJAvatarEquipDef>& All = LXJAvatarEquips::All();
	if (!TestEqual(TEXT("reader returns all 1745 client rows"), All.Num(), 1745))
	{
		return false;
	}

	int32 OutOfOrder = 0;
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		if (All[Index - 1].ItemId >= All[Index].ItemId)
		{
			++OutOfOrder;
		}
	}
	TestEqual(TEXT("reader rows are strictly ascending by ItemId"), OutOfOrder, 0);
	TestEqual(TEXT("first reader row is ItemId 51107"), All[0].ItemId, 51107);
	TestEqual(TEXT("last reader row is ItemId 65334"), All[1744].ItemId, 65334);

	struct FAnchor
	{
		int32 ItemId;
		const TCHAR* Expected[26];
	};
	const TArray<FAnchor> Anchors = {
		{ 51107, { TEXT("51107"), TEXT("2"), TEXT("17"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("0"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ 51178, { TEXT("51178"), TEXT("2"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("3"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ 63344, { TEXT("63344"), TEXT("2"), TEXT("3"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("0"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
		{ 65334, { TEXT("65334"), TEXT("2"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("0"), TEXT("1"), TEXT("0"), TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1"),
			TEXT("1"), TEXT("1"), TEXT("1"), TEXT("1") } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJAvatarEquipDef* Found = LXJAvatarEquips::FindByItemId(Anchor.ItemId);
		if (!TestNotNull(*FString::Printf(TEXT("ItemId %d exists"), Anchor.ItemId), Found))
		{
			continue;
		}
		TArray<FString> Actual;
		LXJAvatarEquipTest::FlattenDef(*Found, Actual);
		const FString Tag = FString::Printf(TEXT("ItemId %d"), Anchor.ItemId);
		for (int32 Index = 0; Index < 26; ++Index)
		{
			TestEqual(*FString::Printf(TEXT("%s token[%d]"), *Tag, Index),
				Actual[Index], FString(Anchor.Expected[Index]));
		}
	}

	int32 Unfindable = 0;
	for (const FLXJAvatarEquipDef& Def : All)
	{
		const FLXJAvatarEquipDef* Found = LXJAvatarEquips::FindByItemId(Def.ItemId);
		TArray<FString> Left;
		TArray<FString> Right;
		if (Found)
		{
			LXJAvatarEquipTest::FlattenDef(*Found, Left);
		}
		LXJAvatarEquipTest::FlattenDef(Def, Right);
		if (!Found || Left != Right)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindByItemId finds every catalog row"), Unfindable, 0);

	TestNull(TEXT("ItemId 0 is not a row"), LXJAvatarEquips::FindByItemId(0));
	TestNull(TEXT("ItemId 51106 is not a row"), LXJAvatarEquips::FindByItemId(51106));
	TestNull(TEXT("ItemId 65335 is not a row"), LXJAvatarEquips::FindByItemId(65335));
	TestNull(TEXT("ItemId -1 is not a row"), LXJAvatarEquips::FindByItemId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
