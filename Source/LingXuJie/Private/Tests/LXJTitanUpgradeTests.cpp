#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJTitanUpgrades.h"
#include "LXJTitanUpgradeTable.h"
#include "Engine/DataTable.h"

// LXJ-618: the imported DataTable asset is the contract: the 55 client TitanUpgradeInfo.bin
// lines (12 tab fields, strict UTF-8), stored literally with row name = decimal UpgradeId and
// terminal rows (NextItemId == 0) carrying the source's empty trailing fields as 0.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanUpgradeTableTest, "LingXuJie.TitanUpgrade.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanUpgradeTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_TitanUpgradeInfo.DT_TitanUpgradeInfo"));
	if (!TestNotNull(TEXT("titan upgrade table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 55 client TitanUpgradeInfo.bin rows are present"), Table->GetRowMap().Num(), 55);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 UpgradeId;
		int32 NextItemId;
		int32 UpgradeCost;
		int32 MaterialCount;
		int32 Material1Id;
		int32 Material1Qty;
		int32 Material2Id;
		int32 Material2Qty;
		int32 Material3Id;
		int32 Material3Qty;
		int32 Material4Id;
		int32 Material4Qty;
	};
	const FAnchor Anchors[] = {
		{ TEXT("55916"), 55916, 55917, 50000, 4, 64220, 1, 64221, 1, 64222, 1, 64223, 1 },
		{ TEXT("55917"), 55917, 55918, 100000, 4, 64220, 2, 64221, 2, 64222, 2, 64223, 2 },
		{ TEXT("55918"), 55918, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 },
		{ TEXT("64362"), 64362, 64363, 150000, 4, 64220, 3, 64221, 3, 64222, 3, 64223, 3 },
		{ TEXT("64368"), 64368, 64369, 350000, 4, 64220, 7, 64221, 7, 64222, 7, 64223, 7 },
		{ TEXT("64369"), 64369, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 },
		{ TEXT("64370"), 64370, 64371, 50000, 4, 64224, 1, 64225, 1, 64226, 1, 64227, 1 },
		{ TEXT("64392"), 64392, 64393, 50000, 4, 64224, 1, 64225, 1, 64226, 1, 64227, 1 },
		{ TEXT("64412"), 64412, 64413, 350000, 4, 64224, 7, 64225, 7, 64226, 7, 64227, 7 },
		{ TEXT("64413"), 64413, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJTitanUpgradeRow* Row = Table->FindRow<FLXJTitanUpgradeRow>(FName(Anchor.RowName), TEXT("TitanUpgradeTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s UpgradeId"), *Tag), Row->UpgradeId, Anchor.UpgradeId);
		TestEqual(*FString::Printf(TEXT("%s NextItemId"), *Tag), Row->NextItemId, Anchor.NextItemId);
		TestEqual(*FString::Printf(TEXT("%s UpgradeCost"), *Tag), Row->UpgradeCost, Anchor.UpgradeCost);
		TestEqual(*FString::Printf(TEXT("%s MaterialCount"), *Tag), Row->MaterialCount, Anchor.MaterialCount);
		TestEqual(*FString::Printf(TEXT("%s Material1Id"), *Tag), Row->Material1Id, Anchor.Material1Id);
		TestEqual(*FString::Printf(TEXT("%s Material1Qty"), *Tag), Row->Material1Qty, Anchor.Material1Qty);
		TestEqual(*FString::Printf(TEXT("%s Material2Id"), *Tag), Row->Material2Id, Anchor.Material2Id);
		TestEqual(*FString::Printf(TEXT("%s Material2Qty"), *Tag), Row->Material2Qty, Anchor.Material2Qty);
		TestEqual(*FString::Printf(TEXT("%s Material3Id"), *Tag), Row->Material3Id, Anchor.Material3Id);
		TestEqual(*FString::Printf(TEXT("%s Material3Qty"), *Tag), Row->Material3Qty, Anchor.Material3Qty);
		TestEqual(*FString::Printf(TEXT("%s Material4Id"), *Tag), Row->Material4Id, Anchor.Material4Id);
		TestEqual(*FString::Printf(TEXT("%s Material4Qty"), *Tag), Row->Material4Qty, Anchor.Material4Qty);
	}
	TSet<int32> Ids;
	TSet<int32> NextIds;
	int32 TerminalRows = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJTitanUpgradeRow* Row = Table->FindRow<FLXJTitanUpgradeRow>(Pair.Key, TEXT("TitanUpgradeTableTest"), false);
		if (Row)
		{
			TestEqual(*FString::Printf(TEXT("row %s name is the decimal UpgradeId"), *Pair.Key.ToString()),
				Pair.Key.ToString(), FString::FromInt(Row->UpgradeId));
			Ids.Add(Row->UpgradeId);
			if (Row->NextItemId == 0)
			{
				++TerminalRows;
			}
			else
			{
				NextIds.Add(Row->NextItemId);
			}
		}
	}
	TestEqual(TEXT("all 55 UpgradeId values are distinct"), Ids.Num(), 55);
	TestEqual(TEXT("all 35 NextItemId values are distinct"), NextIds.Num(), 35);
	TestEqual(TEXT("20 terminal rows (NextItemId == 0)"), TerminalRows, 20);
	int32 TargetsMissing = 0;
	for (const int32 NextId : NextIds)
	{
		if (!Ids.Contains(NextId))
		{
			++TargetsMissing;
		}
	}
	TestEqual(TEXT("every non-zero NextItemId is one of the 55 UpgradeId values"), TargetsMissing, 0);
	return true;
}

// LXJ-618: the C++ reader is filled from DT_TitanUpgradeInfo, sorts by UpgradeId, resolves rows
// by UpgradeId and by NextItemId, and treats 0 as "no next step" rather than a lookup key.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanUpgradeReaderTest, "LingXuJie.TitanUpgrade.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanUpgradeReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 55 rows"), LXJTitanUpgrades::All().Num(), 55);
	if (LXJTitanUpgrades::All().Num() == 55)
	{
		TestEqual(TEXT("row 0 is sorted first by UpgradeId"), LXJTitanUpgrades::All()[0].UpgradeId, 55916);
		TestEqual(TEXT("row 0 next item"), LXJTitanUpgrades::All()[0].NextItemId, 55917);
		TestEqual(TEXT("row 0 cost"), LXJTitanUpgrades::All()[0].UpgradeCost, 50000);
		TestEqual(TEXT("row 0 material count"), LXJTitanUpgrades::All()[0].MaterialCount, 4);
		TestEqual(TEXT("row 0 material 1 id"), LXJTitanUpgrades::All()[0].Material1Id, 64220);
		TestEqual(TEXT("row 0 material 1 qty"), LXJTitanUpgrades::All()[0].Material1Qty, 1);
		TestEqual(TEXT("row 0 material 4 id"), LXJTitanUpgrades::All()[0].Material4Id, 64223);
		TestEqual(TEXT("row 0 material 4 qty"), LXJTitanUpgrades::All()[0].Material4Qty, 1);
		TestEqual(TEXT("last row is sorted last by UpgradeId"), LXJTitanUpgrades::All()[54].UpgradeId, 64413);
		TestEqual(TEXT("last row is terminal"), LXJTitanUpgrades::All()[54].NextItemId, 0);
	}

	const FLXJTitanUpgradeDef* Step = LXJTitanUpgrades::FindByUpgradeId(64370);
	if (TestNotNull(TEXT("64370 exists"), Step))
	{
		TestEqual(TEXT("64370 next item"), Step->NextItemId, 64371);
		TestEqual(TEXT("64370 cost"), Step->UpgradeCost, 50000);
		TestEqual(TEXT("64370 first material"), Step->Material1Id, 64224);
		TestEqual(TEXT("64370 last material"), Step->Material4Id, 64227);
		TestEqual(TEXT("64370 material qty"), Step->Material4Qty, 1);
	}

	const FLXJTitanUpgradeDef* Terminal = LXJTitanUpgrades::FindByUpgradeId(55918);
	if (TestNotNull(TEXT("55918 exists"), Terminal))
	{
		TestEqual(TEXT("55918 is terminal"), Terminal->NextItemId, 0);
		TestEqual(TEXT("55918 cost is 0"), Terminal->UpgradeCost, 0);
		TestEqual(TEXT("55918 material count is 0"), Terminal->MaterialCount, 0);
		TestEqual(TEXT("55918 material 1 is 0"), Terminal->Material1Id, 0);
		TestEqual(TEXT("55918 material 4 qty is 0"), Terminal->Material4Qty, 0);
	}

	const FLXJTitanUpgradeDef* ByNext = LXJTitanUpgrades::FindByNextItemId(55917);
	TestTrue(TEXT("FindByNextItemId(55917) is the 55916 row"), ByNext == LXJTitanUpgrades::FindByUpgradeId(55916));
	const FLXJTitanUpgradeDef* ByNextLast = LXJTitanUpgrades::FindByNextItemId(64413);
	TestTrue(TEXT("FindByNextItemId(64413) is the 64412 row"), ByNextLast == LXJTitanUpgrades::FindByUpgradeId(64412));
	TestNull(TEXT("FindByNextItemId(0) is always null"), LXJTitanUpgrades::FindByNextItemId(0));
	TestNull(TEXT("unknown UpgradeId is not found"), LXJTitanUpgrades::FindByUpgradeId(12345));
	TestNull(TEXT("unknown NextItemId is not found"), LXJTitanUpgrades::FindByNextItemId(12345));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
