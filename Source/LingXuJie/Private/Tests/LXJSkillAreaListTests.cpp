#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJSkillAreaList.h"
#include "LXJSkillAreaListTable.h"
#include "Engine/DataTable.h"

// LXJ-628: the imported DataTable asset is the contract: the 3 client SkillAreaList.bin data
// rows (2 space-separated fields: SkillAreaId, FilePath) keyed by the decimal SkillAreaId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSkillAreaListTableTest,
	"LingXuJie.SkillAreaList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSkillAreaListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_SkillAreaList.DT_SkillAreaList"));
	if (!TestNotNull(TEXT("skill area list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 3 client SkillAreaList.bin data rows are present"),
		Table->GetRowMap().Num(), 3);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 SkillAreaId;
		const TCHAR* FilePath;
	};
	const FAnchor Anchors[] = {
		{ TEXT("1"), 1, TEXT("Resource/SkillArea/11x11_wall.bsad") },
		{ TEXT("2"), 2, TEXT("Resource/SkillArea/13x13_spikewall.bsad") },
		{ TEXT("3"), 3, TEXT("Resource/SkillArea/17x17_lineAttack.bsad") },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJSkillAreaListRow* Row = Table->FindRow<FLXJSkillAreaListRow>(
			FName(Anchor.RowName), TEXT("SkillAreaListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s SkillAreaId"), *Tag), Row->SkillAreaId,
			Anchor.SkillAreaId);
		TestEqual(*FString::Printf(TEXT("%s FilePath"), *Tag), Row->FilePath,
			FString(Anchor.FilePath));
	}

	int32 BadRowNames = 0;
	int32 BadPathPrefix = 0;
	int32 BadPathSuffix = 0;
	int32 EmptyPaths = 0;
	int32 SpaceInPaths = 0;
	TSet<int32> SkillAreaIds;
	TSet<FString> FilePaths;
	int32 SkillAreaIdMin = MAX_int32;
	int32 SkillAreaIdMax = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJSkillAreaListRow* Row = Table->FindRow<FLXJSkillAreaListRow>(Pair.Key,
			TEXT("SkillAreaListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->SkillAreaId))
		{
			++BadRowNames;
		}
		if (!Row->FilePath.StartsWith(TEXT("Resource/SkillArea/")))
		{
			++BadPathPrefix;
		}
		if (!Row->FilePath.EndsWith(TEXT(".bsad")))
		{
			++BadPathSuffix;
		}
		if (Row->FilePath.IsEmpty())
		{
			++EmptyPaths;
		}
		if (Row->FilePath.Contains(TEXT(" ")))
		{
			++SpaceInPaths;
		}
		SkillAreaIds.Add(Row->SkillAreaId);
		FilePaths.Add(Row->FilePath);
		SkillAreaIdMin = FMath::Min(SkillAreaIdMin, Row->SkillAreaId);
		SkillAreaIdMax = FMath::Max(SkillAreaIdMax, Row->SkillAreaId);
	}
	TestEqual(TEXT("row names equal the decimal SkillAreaId on all 3 rows"), BadRowNames, 0);
	TestEqual(TEXT("SkillAreaId has 3 distinct values"), SkillAreaIds.Num(), 3);
	TestEqual(TEXT("SkillAreaId minimum"), SkillAreaIdMin, 1);
	TestEqual(TEXT("SkillAreaId maximum"), SkillAreaIdMax, 3);
	TestEqual(TEXT("FilePath has 3 distinct values"), FilePaths.Num(), 3);
	TestEqual(TEXT("every FilePath starts with Resource/SkillArea/"), BadPathPrefix, 0);
	TestEqual(TEXT("every FilePath ends with .bsad"), BadPathSuffix, 0);
	TestEqual(TEXT("no FilePath is empty"), EmptyPaths, 0);
	TestEqual(TEXT("no FilePath contains a space"), SpaceInPaths, 0);
	TestEqual(TEXT("SkillAreaId 1 exists"), Table->FindRow<FLXJSkillAreaListRow>(FName(TEXT("1")),
		TEXT("SkillAreaListTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("SkillAreaId 4 is not a row"), Table->FindRow<FLXJSkillAreaListRow>(
		FName(TEXT("4")), TEXT("SkillAreaListTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-628: the read-only reader returns the same contract, sorted by SkillAreaId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSkillAreaListReaderTest,
	"LingXuJie.SkillAreaList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSkillAreaListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJSkillAreaDef>& All = LXJSkillAreas::All();
	if (!TestEqual(TEXT("reader returns all 3 client rows"), All.Num(), 3))
	{
		return false;
	}
	TestEqual(TEXT("first row SkillAreaId"), All[0].SkillAreaId, 1);
	TestEqual(TEXT("last row SkillAreaId"), All[2].SkillAreaId, 3);
	TestEqual(TEXT("first row FilePath"), All[0].FilePath,
		FString(TEXT("Resource/SkillArea/11x11_wall.bsad")));
	TestEqual(TEXT("second row FilePath"), All[1].FilePath,
		FString(TEXT("Resource/SkillArea/13x13_spikewall.bsad")));
	TestEqual(TEXT("third row FilePath"), All[2].FilePath,
		FString(TEXT("Resource/SkillArea/17x17_lineAttack.bsad")));

	int32 BadOrder = 0;
	int32 Unfindable = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		if (Index > 0 && All[Index - 1].SkillAreaId >= All[Index].SkillAreaId)
		{
			++BadOrder;
		}
		const FLXJSkillAreaDef* Found = LXJSkillAreas::FindBySkillAreaId(All[Index].SkillAreaId);
		if (!Found || Found->SkillAreaId != All[Index].SkillAreaId)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("catalog is sorted ascending by SkillAreaId"), BadOrder, 0);
	TestEqual(TEXT("FindBySkillAreaId finds every catalog row"), Unfindable, 0);

	const FLXJSkillAreaDef* Area2 = LXJSkillAreas::FindBySkillAreaId(2);
	if (TestNotNull(TEXT("SkillAreaId 2 exists"), Area2))
	{
		TestEqual(TEXT("row 2 FilePath"), Area2->FilePath,
			FString(TEXT("Resource/SkillArea/13x13_spikewall.bsad")));
	}
	TestNull(TEXT("SkillAreaId 0 is not a row"), LXJSkillAreas::FindBySkillAreaId(0));
	TestNull(TEXT("SkillAreaId 4 is not a row"), LXJSkillAreas::FindBySkillAreaId(4));
	TestNull(TEXT("SkillAreaId -1 is not a row"), LXJSkillAreas::FindBySkillAreaId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
