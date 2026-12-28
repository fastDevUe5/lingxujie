#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJTitanPartsKind.h"
#include "LXJTitanPartsKindTable.h"
#include "LXJTitanUpgrades.h"
#include "Engine/DataTable.h"

// LXJ-619: the imported DataTable asset is the contract: the 92 client TitanPartsKind.bin lines
// (3 tab fields, strict UTF-8), stored literally with row name = decimal ItemId, ItemId
// 60001..64079 distinct ascending, Kind 0..3 on 23 rows each, UpgradeRootId one of the 20 chain
// roots of DT_TitanUpgradeInfo (17 groups of 4 rows + 3 groups of 8), every ItemId in DT_Item.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanPartsKindTableTest, "LingXuJie.TitanPartsKind.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanPartsKindTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_TitanPartsKind.DT_TitanPartsKind"));
	if (!TestNotNull(TEXT("titan parts kind table loads"), Table))
	{
		return false;
	}
	UDataTable* ItemTable = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Item.DT_Item"));
	if (!TestNotNull(TEXT("item table loads"), ItemTable))
	{
		return false;
	}
	UDataTable* UpgradeTable = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_TitanUpgradeInfo.DT_TitanUpgradeInfo"));
	if (!TestNotNull(TEXT("titan upgrade table loads"), UpgradeTable))
	{
		return false;
	}
	TestEqual(TEXT("all 92 client TitanPartsKind.bin rows are present"), Table->GetRowMap().Num(), 92);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 ItemId;
		int32 Kind;
		int32 UpgradeRootId;
	};
	const FAnchor Anchors[] = {
		{ TEXT("60001"), 60001, 0, 55916 },
		{ TEXT("60005"), 60005, 0, 64362 },
		{ TEXT("60008"), 60008, 3, 64362 },
		{ TEXT("60012"), 60012, 3, 64365 },
		{ TEXT("64000"), 64000, 0, 55916 },
		{ TEXT("64004"), 64004, 0, 64362 },
		{ TEXT("64011"), 64011, 3, 64365 },
		{ TEXT("64012"), 64012, 0, 64368 },
		{ TEXT("64015"), 64015, 3, 64368 },
		{ TEXT("64016"), 64016, 0, 64370 },
		{ TEXT("64062"), 64062, 2, 64401 },
		{ TEXT("64079"), 64079, 3, 64412 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJTitanPartsKindRow* Row = Table->FindRow<FLXJTitanPartsKindRow>(FName(Anchor.RowName), TEXT("TitanPartsKindTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s ItemId"), *Tag), Row->ItemId, Anchor.ItemId);
		TestEqual(*FString::Printf(TEXT("%s Kind"), *Tag), Row->Kind, Anchor.Kind);
		TestEqual(*FString::Printf(TEXT("%s UpgradeRootId"), *Tag), Row->UpgradeRootId, Anchor.UpgradeRootId);
	}

	TSet<int32> ItemIds;
	TMap<int32, int32> KindCounts;
	TMap<int32, int32> GroupSizes;
	TMap<int32, TArray<int32>> GroupKinds;
	int32 ItemTableHits = 0;
	int32 RootUpgradeHits = 0;
	int32 RootUpgradeMisses = 0;
	int32 RootItemTableHits = 0;
	int32 GenericItemIds = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJTitanPartsKindRow* Row = Table->FindRow<FLXJTitanPartsKindRow>(Pair.Key, TEXT("TitanPartsKindTableTest"), false);
		if (!Row)
		{
			continue;
		}
		const FString RowName = Pair.Key.ToString();
		TestEqual(*FString::Printf(TEXT("row %s name is the decimal ItemId"), *RowName),
			RowName, FString::FromInt(Row->ItemId));
		ItemIds.Add(Row->ItemId);
		KindCounts.FindOrAdd(Row->Kind)++;
		GroupSizes.FindOrAdd(Row->UpgradeRootId)++;
		GroupKinds.FindOrAdd(Row->UpgradeRootId).Add(Row->Kind);
		if (ItemTable->GetRowMap().Contains(FName(*FString::FromInt(Row->ItemId))))
		{
			++ItemTableHits;
		}
		if (Row->ItemId >= 64012 && Row->ItemId <= 64079)
		{
			++GenericItemIds;
		}
		if (UpgradeTable->GetRowMap().Contains(FName(*FString::FromInt(Row->UpgradeRootId))))
		{
			++RootUpgradeHits;
		}
		else
		{
			++RootUpgradeMisses;
		}
		if (ItemTable->GetRowMap().Contains(FName(*FString::FromInt(Row->UpgradeRootId))))
		{
			++RootItemTableHits;
		}
	}
	TestEqual(TEXT("all 92 ItemId values are distinct"), ItemIds.Num(), 92);
	int32 MinItemId = MAX_int32;
	int32 MaxItemId = MIN_int32;
	for (const int32 Id : ItemIds)
	{
		MinItemId = FMath::Min(MinItemId, Id);
		MaxItemId = FMath::Max(MaxItemId, Id);
	}
	TestEqual(TEXT("ItemId range is 60001..64079"), FString::Printf(TEXT("%d..%d"), MinItemId, MaxItemId), FString(TEXT("60001..64079")));
	TestEqual(TEXT("68 rows carry generic ids 64012..64079"), GenericItemIds, 68);
	for (int32 Kind = 0; Kind <= 3; ++Kind)
	{
		TestEqual(*FString::Printf(TEXT("Kind %d has 23 rows"), Kind), KindCounts.FindRef(Kind), 23);
	}
	TestEqual(TEXT("4 distinct Kind values"), KindCounts.Num(), 4);
	TestEqual(TEXT("20 distinct UpgradeRootId values"), GroupSizes.Num(), 20);
	int32 GroupSize4 = 0;
	int32 GroupSize8 = 0;
	TSet<int32> EightRowRoots;
	int32 PatternMismatches = 0;
	TArray<int32> Roots;
	GroupSizes.GetKeys(Roots);
	Roots.Sort();
	for (const int32 Root : Roots)
	{
		const int32 Size = GroupSizes.FindRef(Root);
		if (Size == 4)
		{
			++GroupSize4;
		}
		else if (Size == 8)
		{
			++GroupSize8;
			EightRowRoots.Add(Root);
		}
		const TArray<int32>& Kinds = GroupKinds.FindChecked(Root);
		for (int32 Index = 0; Index < Kinds.Num(); ++Index)
		{
			if (Kinds[Index] != Index % 4)
			{
				++PatternMismatches;
			}
		}
	}
	TestEqual(TEXT("17 groups have 4 rows"), GroupSize4, 17);
	TestEqual(TEXT("3 groups have 8 rows"), GroupSize8, 3);
	TestTrue(TEXT("the 8-row roots are 55916, 64362 and 64365"),
		EightRowRoots.Num() == 3 && EightRowRoots.Contains(55916) && EightRowRoots.Contains(64362) && EightRowRoots.Contains(64365));
	TestEqual(TEXT("every group's Kind sequence is 0,1,2,3 repeating"), PatternMismatches, 0);
	TestEqual(TEXT("92 of 92 ItemId values resolve in DT_Item"), ItemTableHits, 92);
	TestEqual(TEXT("92 of 92 UpgradeRootId values resolve in DT_TitanUpgradeInfo"), RootUpgradeHits, 92);
	TestEqual(TEXT("no UpgradeRootId misses DT_TitanUpgradeInfo"), RootUpgradeMisses, 0);
	TestEqual(TEXT("24 rows have an UpgradeRootId that also exists in DT_Item"), RootItemTableHits, 24);
	for (const int32 Root : Roots)
	{
		if (LXJTitanUpgrades::FindByUpgradeId(Root) == nullptr)
		{
			TestTrue(*FString::Printf(TEXT("root %d is an UpgradeId of the LXJTitanUpgrades catalog"), Root), false);
		}
	}
	TestNull(TEXT("ItemIds and UpgradeRootIds do not overlap (60001 is not a root)"), LXJTitanUpgrades::FindByUpgradeId(60001));
	return true;
}

// LXJ-619: the C++ reader is filled from DT_TitanPartsKind, sorts by ItemId, resolves a row by
// ItemId and all rows of an upgrade root by UpgradeRootId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanPartsKindReaderTest, "LingXuJie.TitanPartsKind.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanPartsKindReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 92 rows"), LXJTitanPartsKind::All().Num(), 92);
	if (LXJTitanPartsKind::All().Num() == 92)
	{
		TestEqual(TEXT("row 0 is sorted first by ItemId"), LXJTitanPartsKind::All()[0].ItemId, 60001);
		TestEqual(TEXT("row 0 kind"), LXJTitanPartsKind::All()[0].Kind, 0);
		TestEqual(TEXT("row 0 root"), LXJTitanPartsKind::All()[0].UpgradeRootId, 55916);
		TestEqual(TEXT("last row is sorted last by ItemId"), LXJTitanPartsKind::All()[91].ItemId, 64079);
		TestEqual(TEXT("last row kind"), LXJTitanPartsKind::All()[91].Kind, 3);
		TestEqual(TEXT("last row root"), LXJTitanPartsKind::All()[91].UpgradeRootId, 64412);
		int32 SortedMismatches = 0;
		for (int32 Index = 1; Index < LXJTitanPartsKind::All().Num(); ++Index)
		{
			if (LXJTitanPartsKind::All()[Index - 1].ItemId >= LXJTitanPartsKind::All()[Index].ItemId)
			{
				++SortedMismatches;
			}
		}
		TestEqual(TEXT("All() is strictly ascending by ItemId"), SortedMismatches, 0);
	}

	const FLXJTitanPartsKindDef* First = LXJTitanPartsKind::FindByItemId(60001);
	if (TestNotNull(TEXT("60001 exists"), First))
	{
		TestEqual(TEXT("60001 is row 0"), First->ItemId, 60001);
		TestEqual(TEXT("60001 kind"), First->Kind, 0);
		TestEqual(TEXT("60001 root"), First->UpgradeRootId, 55916);
		TestTrue(TEXT("FindByItemId(60001) is the first All() entry"), First == &LXJTitanPartsKind::All()[0]);
	}
	const FLXJTitanPartsKindDef* Mid = LXJTitanPartsKind::FindByItemId(64062);
	if (TestNotNull(TEXT("64062 exists"), Mid))
	{
		TestEqual(TEXT("64062 kind"), Mid->Kind, 2);
		TestEqual(TEXT("64062 root"), Mid->UpgradeRootId, 64401);
	}
	const FLXJTitanPartsKindDef* Last = LXJTitanPartsKind::FindByItemId(64079);
	if (TestNotNull(TEXT("64079 exists"), Last))
	{
		TestEqual(TEXT("64079 kind"), Last->Kind, 3);
		TestEqual(TEXT("64079 root"), Last->UpgradeRootId, 64412);
	}
	TestNull(TEXT("unknown ItemId is not found"), LXJTitanPartsKind::FindByItemId(12345));
	TestNull(TEXT("ItemId 0 is not found"), LXJTitanPartsKind::FindByItemId(0));

	const TArray<FLXJTitanPartsKindDef> Root55916 = LXJTitanPartsKind::FindByUpgradeRootId(55916);
	TestEqual(TEXT("root 55916 has 8 rows"), Root55916.Num(), 8);
	if (Root55916.Num() == 8)
	{
		TestEqual(TEXT("root 55916 first ItemId"), Root55916[0].ItemId, 60001);
		TestEqual(TEXT("root 55916 fifth ItemId"), Root55916[4].ItemId, 64000);
		TestEqual(TEXT("root 55916 last ItemId"), Root55916[7].ItemId, 64003);
		TestEqual(TEXT("root 55916 last Kind"), Root55916[7].Kind, 3);
	}
	const TArray<FLXJTitanPartsKindDef> Root64362 = LXJTitanPartsKind::FindByUpgradeRootId(64362);
	TestEqual(TEXT("root 64362 has 8 rows"), Root64362.Num(), 8);
	if (Root64362.Num() == 8)
	{
		TestEqual(TEXT("root 64362 first ItemId"), Root64362[0].ItemId, 60005);
		TestEqual(TEXT("root 64362 last ItemId"), Root64362[7].ItemId, 64007);
	}
	const TArray<FLXJTitanPartsKindDef> Root64365 = LXJTitanPartsKind::FindByUpgradeRootId(64365);
	TestEqual(TEXT("root 64365 has 8 rows"), Root64365.Num(), 8);
	if (Root64365.Num() == 8)
	{
		TestEqual(TEXT("root 64365 first ItemId"), Root64365[0].ItemId, 60009);
		TestEqual(TEXT("root 64365 last ItemId"), Root64365[7].ItemId, 64011);
	}
	const TArray<FLXJTitanPartsKindDef> Root64368 = LXJTitanPartsKind::FindByUpgradeRootId(64368);
	TestEqual(TEXT("root 64368 has 4 rows"), Root64368.Num(), 4);
	if (Root64368.Num() == 4)
	{
		TestEqual(TEXT("root 64368 first ItemId"), Root64368[0].ItemId, 64012);
		TestEqual(TEXT("root 64368 last ItemId"), Root64368[3].ItemId, 64015);
		TestEqual(TEXT("root 64368 last Kind"), Root64368[3].Kind, 3);
	}
	TestEqual(TEXT("unknown root returns an empty list"), LXJTitanPartsKind::FindByUpgradeRootId(12345).Num(), 0);
	TestEqual(TEXT("root 60001 is not a valid group key"), LXJTitanPartsKind::FindByUpgradeRootId(60001).Num(), 0);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
