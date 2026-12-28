#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJGuildPointPlusTimeList.h"
#include "LXJGuildPointPlusTimeListTable.h"
#include "Engine/DataTable.h"

// LXJ-624: the imported DataTable asset is the contract: the 4 client GuildPointPlustimeList.bin
// data rows (6 tab fields: EntryId, Kind, DisplayName, Value1, Value2, Value3) after the count
// header line and the blank line, keyed by the decimal EntryId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJGuildPointPlusTimeListTableTest,
	"LingXuJie.GuildPointPlusTimeList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJGuildPointPlusTimeListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_GuildPointPlusTimeList.DT_GuildPointPlusTimeList"));
	if (!TestNotNull(TEXT("guild point plus time list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 4 client GuildPointPlustimeList.bin data rows are present"),
		Table->GetRowMap().Num(), 4);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 EntryId;
		int32 Kind;
		const TCHAR* DisplayName;
		int32 Value1;
		int32 Value2;
		int32 Value3;
	};
	const FAnchor Anchors[] = {
		{ TEXT("1"), 1, 0, TEXT("[\u95e8\u6d3e]\u6280\u80fd\u70b920%"), 60, 7000, 20 },
		{ TEXT("2"), 2, 1, TEXT("[\u95e8\u6d3e]\u6b66\u529f\u7ecf\u9a8c20%"), 60, 7000, 20 },
		{ TEXT("3"), 3, 2, TEXT("[\u95e8\u6d3e]\u89d2\u8272\u7ecf\u9a8c20%"), 60, 8500, 20 },
		{ TEXT("4"), 4, 3, TEXT("[\u95e8\u6d3e]\u653b\u51fb\u4f24\u5bb3\u4e0a\u534710%"), 60, 9500, 10 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJGuildPointPlusTimeListRow* Row =
			Table->FindRow<FLXJGuildPointPlusTimeListRow>(FName(Anchor.RowName),
				TEXT("GuildPointPlusTimeListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s EntryId"), *Tag), Row->EntryId, Anchor.EntryId);
		TestEqual(*FString::Printf(TEXT("%s Kind"), *Tag), Row->Kind, Anchor.Kind);
		TestEqual(*FString::Printf(TEXT("%s DisplayName"), *Tag), Row->DisplayName,
			FString(Anchor.DisplayName));
		TestEqual(*FString::Printf(TEXT("%s Value1"), *Tag), Row->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("%s Value2"), *Tag), Row->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("%s Value3"), *Tag), Row->Value3, Anchor.Value3);
	}

	int32 BadRowNames = 0;
	int32 BadNameDigits = 0;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	int32 KindMin = MAX_int32;
	int32 KindMax = 0;
	int32 Value1Sixty = 0;
	TSet<int32> EntryIds;
	TSet<int32> KindValues;
	TSet<int32> Value2Values;
	TSet<int32> Value3Values;
	TSet<FString> DisplayNames;

	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJGuildPointPlusTimeListRow* Row =
			Table->FindRow<FLXJGuildPointPlusTimeListRow>(Pair.Key,
				TEXT("GuildPointPlusTimeListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->EntryId))
		{
			++BadRowNames;
		}
		FString Digits;
		for (const TCHAR Ch : Row->DisplayName)
		{
			if (FChar::IsDigit(Ch))
			{
				Digits.AppendChar(Ch);
			}
		}
		if (Digits != FString::FromInt(Row->Value3))
		{
			++BadNameDigits;
		}
		if (Row->Value1 == 60)
		{
			++Value1Sixty;
		}
		EntryIds.Add(Row->EntryId);
		EntryIdMin = FMath::Min(EntryIdMin, Row->EntryId);
		EntryIdMax = FMath::Max(EntryIdMax, Row->EntryId);
		KindValues.Add(Row->Kind);
		KindMin = FMath::Min(KindMin, Row->Kind);
		KindMax = FMath::Max(KindMax, Row->Kind);
		Value2Values.Add(Row->Value2);
		Value3Values.Add(Row->Value3);
		DisplayNames.Add(Row->DisplayName);
	}

	TestEqual(TEXT("every row name is the decimal EntryId"), BadRowNames, 0);
	TestEqual(TEXT("4 distinct EntryIds"), EntryIds.Num(), 4);
	TestEqual(TEXT("EntryId min"), EntryIdMin, 1);
	TestEqual(TEXT("EntryId max"), EntryIdMax, 4);
	TestEqual(TEXT("4 distinct Kind values"), KindValues.Num(), 4);
	TestEqual(TEXT("Kind min"), KindMin, 0);
	TestEqual(TEXT("Kind max"), KindMax, 3);
	TestEqual(TEXT("Value1 is 60 on all 4 rows"), Value1Sixty, 4);
	TestEqual(TEXT("3 distinct Value2 values"), Value2Values.Num(), 3);
	TestTrue(TEXT("Value2 values are 7000/8500/9500"),
		Value2Values.Contains(7000) && Value2Values.Contains(8500) && Value2Values.Contains(9500));
	TestEqual(TEXT("2 distinct Value3 values"), Value3Values.Num(), 2);
	TestTrue(TEXT("Value3 values are 20 and 10"), Value3Values.Contains(20) && Value3Values.Contains(10));
	TestEqual(TEXT("4 distinct DisplayNames"), DisplayNames.Num(), 4);
	TestEqual(TEXT("DisplayName digits equal Value3 on 4/4 rows"), BadNameDigits, 0);
	return true;
}

// LXJ-624: the C++ reader is filled from DT_GuildPointPlusTimeList, keeps a deterministic EntryId
// ascending order and exposes FindByEntryId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJGuildPointPlusTimeListReaderTest,
	"LingXuJie.GuildPointPlusTimeList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJGuildPointPlusTimeListReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 4 rows"), LXJGuildPointPlusTimeList::All().Num(), 4);
	if (LXJGuildPointPlusTimeList::All().Num() == 4)
	{
		const FLXJGuildPointPlusTimeListDef& First = LXJGuildPointPlusTimeList::All()[0];
		TestEqual(TEXT("first row is EntryId 1"), First.EntryId, 1);
		TestEqual(TEXT("first row Kind"), First.Kind, 0);
		TestEqual(TEXT("first row DisplayName"), First.DisplayName,
			FString(TEXT("[\u95e8\u6d3e]\u6280\u80fd\u70b920%")));
		TestEqual(TEXT("first row Value1"), First.Value1, 60);
		TestEqual(TEXT("first row Value2"), First.Value2, 7000);
		TestEqual(TEXT("first row Value3"), First.Value3, 20);
		const FLXJGuildPointPlusTimeListDef& Last = LXJGuildPointPlusTimeList::All()[3];
		TestEqual(TEXT("last row is EntryId 4"), Last.EntryId, 4);
		TestEqual(TEXT("last row Kind"), Last.Kind, 3);
		TestEqual(TEXT("last row DisplayName"), Last.DisplayName,
			FString(TEXT("[\u95e8\u6d3e]\u653b\u51fb\u4f24\u5bb3\u4e0a\u534710%")));
		TestEqual(TEXT("last row Value1"), Last.Value1, 60);
		TestEqual(TEXT("last row Value2"), Last.Value2, 9500);
		TestEqual(TEXT("last row Value3"), Last.Value3, 10);

		bool bAscending = true;
		bool bLookupsMatch = true;
		for (int32 Index = 0; Index < LXJGuildPointPlusTimeList::All().Num(); ++Index)
		{
			const FLXJGuildPointPlusTimeListDef& Def = LXJGuildPointPlusTimeList::All()[Index];
			if (Def.EntryId != Index + 1)
			{
				bAscending = false;
			}
			if (LXJGuildPointPlusTimeList::FindByEntryId(Def.EntryId) != &Def)
			{
				bLookupsMatch = false;
			}
		}
		TestTrue(TEXT("All() is sorted by EntryId 1..4 ascending"), bAscending);
		TestTrue(TEXT("FindByEntryId returns every row of All()"), bLookupsMatch);
	}
	const FLXJGuildPointPlusTimeListDef* Hit = LXJGuildPointPlusTimeList::FindByEntryId(3);
	if (TestNotNull(TEXT("FindByEntryId(3) hits"), Hit))
	{
		TestEqual(TEXT("3 Kind"), Hit->Kind, 2);
		TestEqual(TEXT("3 Value2"), Hit->Value2, 8500);
		TestEqual(TEXT("3 Value3"), Hit->Value3, 20);
	}
	const FLXJGuildPointPlusTimeListDef* HitFour = LXJGuildPointPlusTimeList::FindByEntryId(4);
	if (TestNotNull(TEXT("FindByEntryId(4) hits"), HitFour))
	{
		TestEqual(TEXT("4 Value1"), HitFour->Value1, 60);
		TestEqual(TEXT("4 Value2"), HitFour->Value2, 9500);
		TestEqual(TEXT("4 Value3"), HitFour->Value3, 10);
	}
	TestNull(TEXT("FindByEntryId(0) misses"), LXJGuildPointPlusTimeList::FindByEntryId(0));
	TestNull(TEXT("FindByEntryId(5) misses"), LXJGuildPointPlusTimeList::FindByEntryId(5));
	return true;
}

#endif
