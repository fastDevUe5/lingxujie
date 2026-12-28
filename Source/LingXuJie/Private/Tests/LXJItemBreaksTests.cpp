#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJItemBreaks.h"
#include "LXJItemBreakTable.h"
#include "LXJItemTable.h"
#include "Engine/DataTable.h"

// LXJ-621: the imported DataTable asset is the contract: the 204 client itembreak.bin lines
// (5 tab fields: ItemId, Kind, Amount, TargetItemId, TargetAmount), keyed by the decimal ItemId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemBreakTableTest, "LingXuJie.ItemBreak.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemBreakTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_ItemBreak.DT_ItemBreak"));
	if (!TestNotNull(TEXT("item break table loads"), Table))
	{
		return false;
	}
	UDataTable* ItemTable = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Item.DT_Item"));
	if (!TestNotNull(TEXT("item table loads"), ItemTable))
	{
		return false;
	}
	TestEqual(TEXT("all 204 client itembreak.bin rows are present"), Table->GetRowMap().Num(), 204);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 ItemId;
		int32 Kind;
		int32 Amount;
		int32 TargetItemId;
		int32 TargetAmount;
	};
	const FAnchor Anchors[] = {
		{ TEXT("40003"), 40003, 1, 3, 40001, 3 },
		{ TEXT("40025"), 40025, 1, 4, 40001, 4 },
		{ TEXT("40051"), 40051, 1, 4, 40025, 4 },
		{ TEXT("50101"), 50101, 1, 2, 50100, 2 },
		{ TEXT("50201"), 50201, 1, 2, 50200, 2 },
		{ TEXT("50465"), 50465, 1, 8, 50464, 8 },
		{ TEXT("50472"), 50472, 1, 500, 50464, 500 },
		{ TEXT("50501"), 50501, 1, 10, 50500, 10 },
		{ TEXT("50510"), 50510, 1, 10, 50503, 10 },
		{ TEXT("50511"), 50511, 1, 10, 50510, 10 },
		{ TEXT("51518"), 51518, 1, 256, 51510, 256 },
		{ TEXT("61865"), 61865, 1, 10, 50224, 10 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJItemBreakRow* Row = Table->FindRow<FLXJItemBreakRow>(FName(Anchor.RowName), TEXT("ItemBreakTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s ItemId"), *Tag), Row->ItemId, Anchor.ItemId);
		TestEqual(*FString::Printf(TEXT("%s Kind"), *Tag), Row->Kind, Anchor.Kind);
		TestEqual(*FString::Printf(TEXT("%s Amount"), *Tag), Row->Amount, Anchor.Amount);
		TestEqual(*FString::Printf(TEXT("%s TargetItemId"), *Tag), Row->TargetItemId, Anchor.TargetItemId);
		TestEqual(*FString::Printf(TEXT("%s TargetAmount"), *Tag), Row->TargetAmount, Anchor.TargetAmount);
	}

	int32 BadRowNames = 0;
	int32 BadKinds = 0;
	int32 MismatchedAmounts = 0;
	int32 SelfTargets = 0;
	int32 ItemRefsResolved = 0;
	int32 TargetRefsResolved = 0;
	int32 AlsoRowTargetIds = 0;
	TSet<int32> ItemIds;
	TSet<int32> TargetIds;
	int32 AmountCounts[501] = { 0 };
	int32 AmountMin = MAX_int32;
	int32 AmountMax = 0;

	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJItemBreakRow* Row = Table->FindRow<FLXJItemBreakRow>(Pair.Key, TEXT("ItemBreakTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->ItemId))
		{
			++BadRowNames;
		}
		if (Row->Kind != 1)
		{
			++BadKinds;
		}
		if (Row->Amount != Row->TargetAmount)
		{
			++MismatchedAmounts;
		}
		if (Row->ItemId == Row->TargetItemId)
		{
			++SelfTargets;
		}
		ItemIds.Add(Row->ItemId);
		TargetIds.Add(Row->TargetItemId);
		if (Row->Amount >= 1 && Row->Amount <= 500)
		{
			++AmountCounts[Row->Amount];
		}
		AmountMin = FMath::Min(AmountMin, Row->Amount);
		AmountMax = FMath::Max(AmountMax, Row->Amount);
		if (ItemTable->FindRow<FLXJItemRow>(FName(*FString::FromInt(Row->ItemId)), TEXT("ItemBreakTableTest"), false))
		{
			++ItemRefsResolved;
		}
		if (ItemTable->FindRow<FLXJItemRow>(FName(*FString::FromInt(Row->TargetItemId)), TEXT("ItemBreakTableTest"), false))
		{
			++TargetRefsResolved;
		}
	}
	for (const int32 TargetId : TargetIds)
	{
		if (ItemIds.Contains(TargetId))
		{
			++AlsoRowTargetIds;
		}
	}

	TestEqual(TEXT("every row name is the decimal ItemId"), BadRowNames, 0);
	TestEqual(TEXT("204 distinct ItemIds"), ItemIds.Num(), 204);
	TestEqual(TEXT("Kind is 1 on all rows"), BadKinds, 0);
	TestEqual(TEXT("TargetAmount equals Amount on all rows"), MismatchedAmounts, 0);
	TestEqual(TEXT("ItemId never equals TargetItemId"), SelfTargets, 0);
	TestEqual(TEXT("ItemId refs that resolve in DT_Item"), ItemRefsResolved, 204);
	TestEqual(TEXT("TargetItemId refs that resolve in DT_Item"), TargetRefsResolved, 204);
	TestEqual(TEXT("38 distinct TargetItemIds"), TargetIds.Num(), 38);
	TestEqual(TEXT("30 TargetItemIds are also ItemId rows"), AlsoRowTargetIds, 30);
	TestEqual(TEXT("Amount min"), AmountMin, 2);
	TestEqual(TEXT("Amount max"), AmountMax, 500);
	TestEqual(TEXT("Amount 2 rows"), AmountCounts[2], 17);
	TestEqual(TEXT("Amount 3 rows"), AmountCounts[3], 22);
	TestEqual(TEXT("Amount 4 rows"), AmountCounts[4], 121);
	TestEqual(TEXT("Amount 6 rows"), AmountCounts[6], 22);
	TestEqual(TEXT("Amount 10 rows"), AmountCounts[10], 8);
	TestEqual(TEXT("Amount 500 rows"), AmountCounts[500], 1);
	int32 AmountValueCount = 0;
	for (int32 Value = 1; Value <= 500; ++Value)
	{
		if (AmountCounts[Value] > 0)
		{
			++AmountValueCount;
		}
	}
	TestEqual(TEXT("18 distinct Amount values"), AmountValueCount, 18);

	// The 8 TargetItemId values that are not ItemId rows of this table (still DT_Item rows).
	const int32 NonRowTargets[] = { 40001, 40002, 50100, 50200, 50224, 50464, 50500, 51510 };
	for (const int32 TargetId : NonRowTargets)
	{
		TestTrue(*FString::Printf(TEXT("target %d is a TargetItemId"), TargetId), TargetIds.Contains(TargetId));
		TestFalse(*FString::Printf(TEXT("target %d is not an ItemId row"), TargetId), ItemIds.Contains(TargetId));
	}
	return true;
}

// LXJ-621: the C++ reader is filled from DT_ItemBreak, keeps a deterministic ItemId ascending
// order and exposes both ItemId and TargetItemId lookup.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemBreakReaderTest, "LingXuJie.ItemBreak.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemBreakReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 204 rows"), LXJItemBreaks::All().Num(), 204);
	if (LXJItemBreaks::All().Num() == 204)
	{
		const FLXJItemBreakDef& First = LXJItemBreaks::All()[0];
		TestEqual(TEXT("first row is ItemId 40003"), First.ItemId, 40003);
		TestEqual(TEXT("first row Kind"), First.Kind, 1);
		TestEqual(TEXT("first row Amount"), First.Amount, 3);
		TestEqual(TEXT("first row TargetItemId"), First.TargetItemId, 40001);
		TestEqual(TEXT("first row TargetAmount"), First.TargetAmount, 3);
		const FLXJItemBreakDef& Last = LXJItemBreaks::All()[203];
		TestEqual(TEXT("last row is ItemId 61865"), Last.ItemId, 61865);
		TestEqual(TEXT("last row Kind"), Last.Kind, 1);
		TestEqual(TEXT("last row Amount"), Last.Amount, 10);
		TestEqual(TEXT("last row TargetItemId"), Last.TargetItemId, 50224);
		TestEqual(TEXT("last row TargetAmount"), Last.TargetAmount, 10);

		bool bAscending = true;
		bool bLookupsMatch = true;
		for (int32 Index = 0; Index < LXJItemBreaks::All().Num(); ++Index)
		{
			const FLXJItemBreakDef& Def = LXJItemBreaks::All()[Index];
			if (Index > 0 && LXJItemBreaks::All()[Index - 1].ItemId >= Def.ItemId)
			{
				bAscending = false;
			}
			if (LXJItemBreaks::FindByItemId(Def.ItemId) != &Def)
			{
				bLookupsMatch = false;
			}
		}
		TestTrue(TEXT("All() is strictly ascending by ItemId"), bAscending);
		TestTrue(TEXT("FindByItemId returns the same row for all 204 entries"), bLookupsMatch);
	}

	const FLXJItemBreakDef* SilverThread = LXJItemBreaks::FindByItemId(50101);
	if (TestNotNull(TEXT("ItemId 50101 exists"), SilverThread))
	{
		TestEqual(TEXT("50101 TargetItemId"), SilverThread->TargetItemId, 50100);
		TestEqual(TEXT("50101 Amount"), SilverThread->Amount, 2);
	}
	const FLXJItemBreakDef* GodBadge = LXJItemBreaks::FindByItemId(50472);
	if (TestNotNull(TEXT("ItemId 50472 exists"), GodBadge))
	{
		TestEqual(TEXT("50472 TargetItemId"), GodBadge->TargetItemId, 50464);
		TestEqual(TEXT("50472 Amount"), GodBadge->Amount, 500);
		TestEqual(TEXT("50472 TargetAmount"), GodBadge->TargetAmount, 500);
	}
	const FLXJItemBreakDef* DragonPearl = LXJItemBreaks::FindByItemId(61865);
	if (TestNotNull(TEXT("ItemId 61865 exists"), DragonPearl))
	{
		TestEqual(TEXT("61865 TargetItemId"), DragonPearl->TargetItemId, 50224);
		TestEqual(TEXT("61865 Amount"), DragonPearl->Amount, 10);
	}

	const TArray<FLXJItemBreakDef> IntoStarStone = LXJItemBreaks::FindByTargetItemId(50464);
	TestEqual(TEXT("TargetItemId 50464 has 8 rows"), IntoStarStone.Num(), 8);
	if (IntoStarStone.Num() == 8)
	{
		const FLXJItemBreakDef& FirstIntoStarStone = IntoStarStone[0];
		TestEqual(TEXT("50464 first row ItemId"), FirstIntoStarStone.ItemId, 50465);
		TestEqual(TEXT("50464 first row Amount"), FirstIntoStarStone.Amount, 8);
		const FLXJItemBreakDef& LastIntoStarStone = IntoStarStone[7];
		TestEqual(TEXT("50464 last row ItemId"), LastIntoStarStone.ItemId, 50472);
		TestEqual(TEXT("50464 last row Amount"), LastIntoStarStone.Amount, 500);
	}
	const TArray<FLXJItemBreakDef> IntoLineFur = LXJItemBreaks::FindByTargetItemId(50100);
	TestEqual(TEXT("TargetItemId 50100 has 1 row"), IntoLineFur.Num(), 1);
	if (IntoLineFur.Num() == 1)
	{
		TestEqual(TEXT("50100 row is ItemId 50101"), IntoLineFur[0].ItemId, 50101);
	}
	// 40003 is an ItemId row of this table but not one of the 38 TargetItemId values.
	TestEqual(TEXT("TargetItemId 40003 has no originating rows"),
		LXJItemBreaks::FindByTargetItemId(40003).Num(), 0);

	TestTrue(TEXT("ItemId 0 is not found"), LXJItemBreaks::FindByItemId(0) == nullptr);
	TestTrue(TEXT("ItemId 40002 is not found"), LXJItemBreaks::FindByItemId(40002) == nullptr);
	TestTrue(TEXT("ItemId 50100 is not found as a row"), LXJItemBreaks::FindByItemId(50100) == nullptr);
	TestTrue(TEXT("ItemId 61866 is not found"), LXJItemBreaks::FindByItemId(61866) == nullptr);
	TestTrue(TEXT("ItemId -1 is not found"), LXJItemBreaks::FindByItemId(-1) == nullptr);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
