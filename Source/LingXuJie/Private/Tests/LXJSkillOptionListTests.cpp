#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJSkillOptions.h"
#include "LXJSkillOptionTable.h"
#include "LXJSkillTable.h"
#include "Engine/DataTable.h"

// LXJ-620: the imported DataTable asset is the contract: the 27 client SkillOptionList.bin lines
// (21 tab fields: OptionId, Tier, GroupId, Level, OptionSkillId plus 4 (Attr, Value) pairs with
// zero-padded tails), keyed by the decimal OptionId (1..27 consecutive).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSkillOptionListTableTest, "LingXuJie.SkillOptionList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSkillOptionListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_SkillOptionList.DT_SkillOptionList"));
	if (!TestNotNull(TEXT("skill option list table loads"), Table))
	{
		return false;
	}
	UDataTable* SkillTable = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Skill.DT_Skill"));
	if (!TestNotNull(TEXT("skill table loads"), SkillTable))
	{
		return false;
	}
	TestEqual(TEXT("all 27 client SkillOptionList.bin rows are present"), Table->GetRowMap().Num(), 27);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 OptionId;
		int32 Tier;
		int32 GroupId;
		int32 Level;
		int32 OptionSkillId;
		int32 Attr1;
		float Value1;
		int32 Attr2;
		float Value2;
		int32 Attr3;
		float Value3;
		int32 Attr4;
		float Value4;
	};
	const FAnchor Anchors[] = {
		{ TEXT("1"), 1, 1, 1, 1, 10800, 1, 100.0f, 2, 0.03f, 3, -0.02f, 5, -0.02f },
		{ TEXT("4"), 4, 1, 3, 1, 10803, 3, 0.05f, 1, -50.0f, 2, 0.03f, 0, 0.0f },
		{ TEXT("13"), 13, 2, 11, 1, 10812, 6, 100.0f, 7, -100.0f, 10, -0.02f, 9, -0.02f },
		{ TEXT("18"), 18, 2, 12, 3, 10817, 7, 400.0f, 6, -200.0f, 10, -0.05f, 9, -0.05f },
		{ TEXT("19"), 19, 2, 13, 1, 10818, 8, 100.0f, 6, -100.0f, 7, -100.0f, 0, 0.0f },
		{ TEXT("22"), 22, 2, 14, 1, 10821, 10, 0.05f, 9, -0.02f, 6, -100.0f, 0, 0.0f },
		{ TEXT("27"), 27, 2, 15, 3, 10826, 9, 0.2f, 10, -0.05f, 7, -200.0f, 0, 0.0f },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJSkillOptionRow* Row = Table->FindRow<FLXJSkillOptionRow>(FName(Anchor.RowName), TEXT("SkillOptionListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s OptionId"), *Tag), Row->OptionId, Anchor.OptionId);
		TestEqual(*FString::Printf(TEXT("%s Tier"), *Tag), Row->Tier, Anchor.Tier);
		TestEqual(*FString::Printf(TEXT("%s GroupId"), *Tag), Row->GroupId, Anchor.GroupId);
		TestEqual(*FString::Printf(TEXT("%s Level"), *Tag), Row->Level, Anchor.Level);
		TestEqual(*FString::Printf(TEXT("%s OptionSkillId"), *Tag), Row->OptionSkillId, Anchor.OptionSkillId);
		TestEqual(*FString::Printf(TEXT("%s Attr1"), *Tag), Row->Attr1, Anchor.Attr1);
		TestEqual(*FString::Printf(TEXT("%s Value1"), *Tag), Row->Value1, Anchor.Value1, 1e-5f);
		TestEqual(*FString::Printf(TEXT("%s Attr2"), *Tag), Row->Attr2, Anchor.Attr2);
		TestEqual(*FString::Printf(TEXT("%s Value2"), *Tag), Row->Value2, Anchor.Value2, 1e-5f);
		TestEqual(*FString::Printf(TEXT("%s Attr3"), *Tag), Row->Attr3, Anchor.Attr3);
		TestEqual(*FString::Printf(TEXT("%s Value3"), *Tag), Row->Value3, Anchor.Value3, 1e-5f);
		TestEqual(*FString::Printf(TEXT("%s Attr4"), *Tag), Row->Attr4, Anchor.Attr4);
		TestEqual(*FString::Printf(TEXT("%s Value4"), *Tag), Row->Value4, Anchor.Value4, 1e-5f);
	}

	int32 BadRowNames = 0;
	int32 BadOptionIds = 0;
	int32 BadSkillIds = 0;
	TSet<int32> OptionIds;
	int32 TierCounts[3] = { 0, 0, 0 };
	int32 GroupCounts[8] = { 0, 0, 0, 0, 0, 0, 0, 0 };
	int32 LevelCounts[4] = { 0, 0, 0, 0 };
	int32 PairCountRows[5] = { 0, 0, 0, 0, 0 };
	int32 BadTailRows = 0;
	int32 AttrCounts[11] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
	int32 SkillRefsResolved = 0;
	TSet<int32> SkillRefs;
	TSet<FString> GroupKeys;
	TSet<int32> GroupOptionIds[8];
	TSet<int32> GroupSkillIds[8];
	TSet<int32> GroupLevels[8];

	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJSkillOptionRow* Row = Table->FindRow<FLXJSkillOptionRow>(Pair.Key, TEXT("SkillOptionListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->OptionId))
		{
			++BadRowNames;
		}
		if (Row->OptionId < 1 || Row->OptionId > 27)
		{
			++BadOptionIds;
			continue;
		}
		OptionIds.Add(Row->OptionId);
		if (Row->Tier < 1 || Row->Tier > 2)
		{
			continue;
		}
		++TierCounts[Row->Tier];

		int32 GroupIndex = -1;
		if (Row->GroupId == 1) { GroupIndex = 0; }
		else if (Row->GroupId == 3) { GroupIndex = 1; }
		else if (Row->GroupId == 4) { GroupIndex = 2; }
		else if (Row->GroupId >= 11 && Row->GroupId <= 15) { GroupIndex = Row->GroupId - 8; }
		if (GroupIndex >= 0)
		{
			++GroupCounts[GroupIndex];
			GroupOptionIds[GroupIndex].Add(Row->OptionId);
			GroupSkillIds[GroupIndex].Add(Row->OptionSkillId);
			GroupLevels[GroupIndex].Add(Row->Level);
		}
		GroupKeys.Add(FString::Printf(TEXT("%d/%d"), Row->Tier, Row->GroupId));
		if (Row->Level >= 1 && Row->Level <= 3)
		{
			++LevelCounts[Row->Level];
		}

		const int32 Attrs[4] = { Row->Attr1, Row->Attr2, Row->Attr3, Row->Attr4 };
		int32 PairCount = 0;
		for (int32 Slot = 0; Slot < 4; ++Slot)
		{
			if (Attrs[Slot] != 0)
			{
				++PairCount;
				if (Attrs[Slot] >= 1 && Attrs[Slot] <= 10)
				{
					++AttrCounts[Attrs[Slot]];
				}
			}
		}
		++PairCountRows[PairCount];
		// The four pairs are a prefix: after the first zero Attr every following Attr is zero.
		bool bSeenZero = false;
		for (int32 Slot = 0; Slot < 4; ++Slot)
		{
			if (Attrs[Slot] == 0)
			{
				bSeenZero = true;
			}
			else if (bSeenZero)
			{
				++BadTailRows;
				break;
			}
		}
		// The four zero-padded tails use Value 0.
		if ((Row->Attr4 == 0 && Row->Value4 != 0.0f) || (Row->Attr3 == 0 && Row->Value3 != 0.0f)
			|| (Row->Attr2 == 0 && Row->Value2 != 0.0f))
		{
			++BadTailRows;
		}

		SkillRefs.Add(Row->OptionSkillId);
		if (SkillTable->FindRow<FLXJSkillRow>(FName(*FString::FromInt(Row->OptionSkillId)), TEXT("SkillOptionListTableTest"), false))
		{
			++SkillRefsResolved;
		}
		if (Row->OptionSkillId < 10800 || Row->OptionSkillId > 10826)
		{
			++BadSkillIds;
		}
	}

	TestEqual(TEXT("every row name is the decimal OptionId"), BadRowNames, 0);
	TestEqual(TEXT("27 distinct OptionIds"), OptionIds.Num(), 27);
	TestEqual(TEXT("OptionId stays inside 1..27"), BadOptionIds, 0);
	TestEqual(TEXT("OptionSkillId stays inside 10800..10826"), BadSkillIds, 0);
	TestEqual(TEXT("Tier 1 rows"), TierCounts[1], 9);
	TestEqual(TEXT("Tier 2 rows"), TierCounts[2], 18);
	TestEqual(TEXT("GroupId 1 rows"), GroupCounts[0], 3);
	TestEqual(TEXT("GroupId 3 rows"), GroupCounts[1], 6);
	TestEqual(TEXT("GroupId 4 rows"), GroupCounts[2], 3);
	TestEqual(TEXT("GroupId 11 rows"), GroupCounts[3], 3);
		TestEqual(TEXT("GroupId 12 rows"), GroupCounts[4], 3);
		TestEqual(TEXT("GroupId 13 rows"), GroupCounts[5], 3);
		TestEqual(TEXT("GroupId 14 rows"), GroupCounts[6], 3);
		TestEqual(TEXT("GroupId 15 rows"), GroupCounts[7], 3);
	TestEqual(TEXT("9 distinct Tier/GroupId keys"), GroupKeys.Num(), 9);
	TestEqual(TEXT("Level 1 rows"), LevelCounts[1], 9);
	TestEqual(TEXT("Level 2 rows"), LevelCounts[2], 9);
	TestEqual(TEXT("Level 3 rows"), LevelCounts[3], 9);
	TestEqual(TEXT("rows with 4 (Attr, Value) pairs"), PairCountRows[4], 9);
	TestEqual(TEXT("rows with 3 (Attr, Value) pairs"), PairCountRows[3], 18);
	TestEqual(TEXT("no malformed pair rows / tail violations"), BadTailRows, 0);
	TestEqual(TEXT("Attr 1 occurrences"), AttrCounts[1], 12);
	TestEqual(TEXT("Attr 2 occurrences"), AttrCounts[2], 12);
	TestEqual(TEXT("Attr 3 occurrences"), AttrCounts[3], 6);
	TestEqual(TEXT("Attr 4 occurrences"), AttrCounts[4], 3);
	TestEqual(TEXT("Attr 5 occurrences"), AttrCounts[5], 6);
	TestEqual(TEXT("Attr 6 occurrences"), AttrCounts[6], 12);
	TestEqual(TEXT("Attr 7 occurrences"), AttrCounts[7], 12);
	TestEqual(TEXT("Attr 8 occurrences"), AttrCounts[8], 3);
	TestEqual(TEXT("Attr 9 occurrences"), AttrCounts[9], 12);
	TestEqual(TEXT("Attr 10 occurrences"), AttrCounts[10], 12);
	TestEqual(TEXT("Options referencing DT_Skill"), SkillRefsResolved, 13);
	TestEqual(TEXT("27 distinct OptionSkillIds"), SkillRefs.Num(), 27);

	const int32 ExpectedGroupSize[8] = { 3, 6, 3, 3, 3, 3, 3, 3 };
	for (int32 Group = 0; Group < 8; ++Group)
	{
		TestEqual(*FString::Printf(TEXT("group %d row count"), Group), GroupOptionIds[Group].Num(), ExpectedGroupSize[Group]);
		TestEqual(*FString::Printf(TEXT("group %d reads levels 1..3"), Group), GroupLevels[Group].Num(), 3);
		TestEqual(*FString::Printf(TEXT("group %d distinct OptionSkillIds"), Group), GroupSkillIds[Group].Num(), ExpectedGroupSize[Group]);
	}
	return true;
}

// LXJ-620: the C++ reader is filled from DT_SkillOptionList, keeps a deterministic OptionId
// ascending order and exposes both OptionId and OptionSkillId lookup.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSkillOptionListReaderTest, "LingXuJie.SkillOptionList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSkillOptionListReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 27 rows"), LXJSkillOptions::All().Num(), 27);
	if (LXJSkillOptions::All().Num() == 27)
	{
		const FLXJSkillOptionDef& First = LXJSkillOptions::All()[0];
		TestEqual(TEXT("first row is OptionId 1"), First.OptionId, 1);
		TestEqual(TEXT("first row Tier"), First.Tier, 1);
		TestEqual(TEXT("first row GroupId"), First.GroupId, 1);
		TestEqual(TEXT("first row Level"), First.Level, 1);
		TestEqual(TEXT("first row OptionSkillId"), First.OptionSkillId, 10800);
		const FLXJSkillOptionDef& Last = LXJSkillOptions::All()[26];
		TestEqual(TEXT("last row is OptionId 27"), Last.OptionId, 27);
		TestEqual(TEXT("last row Tier"), Last.Tier, 2);
		TestEqual(TEXT("last row GroupId"), Last.GroupId, 15);
		TestEqual(TEXT("last row Level"), Last.Level, 3);
		TestEqual(TEXT("last row OptionSkillId"), Last.OptionSkillId, 10826);

		bool bAscending = true;
		bool bLookupsMatch = true;
		TSet<int32> SkillIds;
		for (int32 Index = 0; Index < LXJSkillOptions::All().Num(); ++Index)
		{
			const FLXJSkillOptionDef& Def = LXJSkillOptions::All()[Index];
			if (Index > 0)
			{
				const FLXJSkillOptionDef& Prev = LXJSkillOptions::All()[Index - 1];
				if (Prev.OptionId >= Def.OptionId)
				{
					bAscending = false;
				}
			}
			if (LXJSkillOptions::FindByOptionId(Def.OptionId) != &Def)
			{
				bLookupsMatch = false;
			}
			if (LXJSkillOptions::FindByOptionSkillId(Def.OptionSkillId) != &Def)
			{
				bLookupsMatch = false;
			}
			SkillIds.Add(Def.OptionSkillId);
		}
		TestTrue(TEXT("All() is strictly ascending by OptionId"), bAscending);
		TestTrue(TEXT("both lookups return the same row for all 27 entries"), bLookupsMatch);
		TestEqual(TEXT("27 distinct OptionSkillIds"), SkillIds.Num(), 27);
	}

	const FLXJSkillOptionDef* FullPairs = LXJSkillOptions::FindByOptionId(13);
	if (TestNotNull(TEXT("OptionId 13 exists"), FullPairs))
	{
		TestEqual(TEXT("OptionId 13 Tier"), FullPairs->Tier, 2);
		TestEqual(TEXT("OptionId 13 GroupId"), FullPairs->GroupId, 11);
		TestEqual(TEXT("OptionId 13 Level"), FullPairs->Level, 1);
		TestEqual(TEXT("OptionId 13 OptionSkillId"), FullPairs->OptionSkillId, 10812);
		TestEqual(TEXT("OptionId 13 Attr1"), FullPairs->Attr1, 6);
		TestEqual(TEXT("OptionId 13 Value1"), FullPairs->Value1, 100.0f, 1e-5f);
		TestEqual(TEXT("OptionId 13 Attr4"), FullPairs->Attr4, 9);
		TestEqual(TEXT("OptionId 13 Value4"), FullPairs->Value4, -0.02f, 1e-5f);
	}
	const FLXJSkillOptionDef* ThreePairs = LXJSkillOptions::FindByOptionId(22);
	if (TestNotNull(TEXT("OptionId 22 exists"), ThreePairs))
	{
		TestEqual(TEXT("OptionId 22 OptionSkillId"), ThreePairs->OptionSkillId, 10821);
		TestEqual(TEXT("OptionId 22 Attr3"), ThreePairs->Attr3, 6);
		TestEqual(TEXT("OptionId 22 Value3"), ThreePairs->Value3, -100.0f, 1e-5f);
		TestEqual(TEXT("OptionId 22 Attr4 is the zero pad"), ThreePairs->Attr4, 0);
		TestEqual(TEXT("OptionId 22 Value4 is the zero pad"), ThreePairs->Value4, 0.0f, 1e-5f);
	}
	const FLXJSkillOptionDef* BySkill = LXJSkillOptions::FindByOptionSkillId(10817);
	if (TestNotNull(TEXT("OptionSkillId 10817 exists"), BySkill))
	{
		TestEqual(TEXT("OptionSkillId 10817 is OptionId 18"), BySkill->OptionId, 18);
		TestEqual(TEXT("OptionSkillId 10817 Tier"), BySkill->Tier, 2);
		TestEqual(TEXT("OptionSkillId 10817 GroupId"), BySkill->GroupId, 12);
		TestEqual(TEXT("OptionSkillId 10817 Level"), BySkill->Level, 3);
	}
	const FLXJSkillOptionDef* FirstBySkill = LXJSkillOptions::FindByOptionSkillId(10800);
	if (TestNotNull(TEXT("OptionSkillId 10800 exists"), FirstBySkill))
	{
		TestEqual(TEXT("OptionSkillId 10800 is OptionId 1"), FirstBySkill->OptionId, 1);
		TestEqual(TEXT("OptionSkillId 10800 Attr1"), FirstBySkill->Attr1, 1);
		TestEqual(TEXT("OptionSkillId 10800 Value1"), FirstBySkill->Value1, 100.0f, 1e-5f);
	}

	TestTrue(TEXT("OptionId 0 is not found"), LXJSkillOptions::FindByOptionId(0) == nullptr);
	TestTrue(TEXT("OptionId 28 is not found"), LXJSkillOptions::FindByOptionId(28) == nullptr);
	TestTrue(TEXT("OptionId -1 is not found"), LXJSkillOptions::FindByOptionId(-1) == nullptr);
	TestTrue(TEXT("OptionId 999 is not found"), LXJSkillOptions::FindByOptionId(999) == nullptr);
	TestTrue(TEXT("OptionSkillId 10799 is not found"), LXJSkillOptions::FindByOptionSkillId(10799) == nullptr);
	TestTrue(TEXT("OptionSkillId 10827 is not found"), LXJSkillOptions::FindByOptionSkillId(10827) == nullptr);
	TestTrue(TEXT("OptionSkillId 0 is not found"), LXJSkillOptions::FindByOptionSkillId(0) == nullptr);
	TestTrue(TEXT("OptionSkillId -1 is not found"), LXJSkillOptions::FindByOptionSkillId(-1) == nullptr);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
