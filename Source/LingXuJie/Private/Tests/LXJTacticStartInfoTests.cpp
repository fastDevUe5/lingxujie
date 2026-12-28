#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJTacticStartInfo.h"
#include "LXJTacticStartInfoTable.h"
#include "Engine/DataTable.h"

// LXJ-639: the imported DataTable asset is the contract: the 17 client tacticstartinfo.bin
// rows (TacticId 2000..2016 is the row name; DisplayName is the CP949 Korean name; StartEffect
// is the jinNN_start.beff name; the remaining 17 columns are literal integers).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTacticStartInfoTableTest,
	"LingXuJie.TacticStartInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTacticStartInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_TacticStartInfo.DT_TacticStartInfo"));
	if (!TestNotNull(TEXT("tactic start info table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 17 client tacticstartinfo.bin rows are present"),
		Table->GetRowMap().Num(), 17);

	struct FAnchor
	{
		const TCHAR* RowName;
		const TCHAR* DisplayName;
		int32 MemberCount;
		int32 Value4;
		int32 Value5;
		const TCHAR* StartEffect;
		int32 PosX1, PosY1, PosX2, PosY2, PosX3, PosY3;
		int32 PosX4, PosY4, PosX5, PosY5, PosX6, PosY6;
	};
	const FAnchor Anchors[] = {
		{ TEXT("2000"), TEXT("\uc0bc\uc9c4\ubc95"), 3, 0, 100, TEXT("jin01_start.beff"),
			200, 200, -200, 200, 0, 0, 0, 0, 0, 0, 0, 0 },
		{ TEXT("2004"), TEXT("\ud0dc\uadf9\uc9c4"), 4, 51, 10, TEXT("jin05_start.beff"),
			-150, -450, -300, 0, -150, 450, 0, 0, 0, 0, 0, 0 },
		{ TEXT("2009"), TEXT("\uc5b4\ub9dd\uc9c4"), 6, 129, 10, TEXT("jin10_start.beff"),
			400, 0, 600, 300, 400, 600, 0, 600, -200, 300, 0, 0 },
		{ TEXT("2013"), TEXT("\ud55c\ub9e4\uac80\uc9c4"), 3, 0, 200, TEXT("jin14_start.beff"),
			200, 0, -200, 0, 0, 0, 0, 0, 0, 0, 0, 0 },
		{ TEXT("2014"), TEXT("\ucc9c\uac15\ubd81\ub450\uc9c4"), 7, 245, 10, TEXT("jin15_start.beff"),
			200, 0, 400, -200, 400, -400, -300, 0, -600, 200, -500, 400 },
		{ TEXT("2016"), TEXT("\uc9c4\ubb34\uce60\uc808\uc9c4"), 7, 295, 10, TEXT("jin17_start.beff"),
			200, 0, -200, 0, 100, 200, 300, 200, -100, 200, -300, 200 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJTacticStartInfoRow* Row = Table->FindRow<FLXJTacticStartInfoRow>(
			FName(Anchor.RowName), TEXT("TacticStartInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s TacticId"), *Tag), Row->TacticId, FCString::Atoi(Anchor.RowName));
		TestEqual(*FString::Printf(TEXT("%s DisplayName"), *Tag), Row->DisplayName, FString(Anchor.DisplayName));
		TestEqual(*FString::Printf(TEXT("%s MemberCount"), *Tag), Row->MemberCount, Anchor.MemberCount);
		TestEqual(*FString::Printf(TEXT("%s Value3"), *Tag), Row->Value3, 8000);
		TestEqual(*FString::Printf(TEXT("%s Value4"), *Tag), Row->Value4, Anchor.Value4);
		TestEqual(*FString::Printf(TEXT("%s Value5"), *Tag), Row->Value5, Anchor.Value5);
		TestEqual(*FString::Printf(TEXT("%s StartEffect"), *Tag), Row->StartEffect, FString(Anchor.StartEffect));
		TestEqual(*FString::Printf(TEXT("%s TacticIdCopy"), *Tag), Row->TacticIdCopy, FCString::Atoi(Anchor.RowName));
		TestEqual(*FString::Printf(TEXT("%s PosX1"), *Tag), Row->PosX1, Anchor.PosX1);
		TestEqual(*FString::Printf(TEXT("%s PosY1"), *Tag), Row->PosY1, Anchor.PosY1);
		TestEqual(*FString::Printf(TEXT("%s PosX2"), *Tag), Row->PosX2, Anchor.PosX2);
		TestEqual(*FString::Printf(TEXT("%s PosY2"), *Tag), Row->PosY2, Anchor.PosY2);
		TestEqual(*FString::Printf(TEXT("%s PosX3"), *Tag), Row->PosX3, Anchor.PosX3);
		TestEqual(*FString::Printf(TEXT("%s PosY3"), *Tag), Row->PosY3, Anchor.PosY3);
		TestEqual(*FString::Printf(TEXT("%s PosX4"), *Tag), Row->PosX4, Anchor.PosX4);
		TestEqual(*FString::Printf(TEXT("%s PosY4"), *Tag), Row->PosY4, Anchor.PosY4);
		TestEqual(*FString::Printf(TEXT("%s PosX5"), *Tag), Row->PosX5, Anchor.PosX5);
		TestEqual(*FString::Printf(TEXT("%s PosY5"), *Tag), Row->PosY5, Anchor.PosY5);
		TestEqual(*FString::Printf(TEXT("%s PosX6"), *Tag), Row->PosX6, Anchor.PosX6);
		TestEqual(*FString::Printf(TEXT("%s PosY6"), *Tag), Row->PosY6, Anchor.PosY6);
	}

	int32 BadRowNames = 0;
	int32 BadValue3 = 0;
	int32 BadIdCopy = 0;
	int32 BadEffect = 0;
	int32 BadNonzeroPairs = 0;
	int32 Count3 = 0, Count4 = 0, Count5 = 0, Count6 = 0, Count7 = 0;
	int32 Value5_10 = 0, Value5_100 = 0, Value5_200 = 0;
	TSet<int32> TacticIds;
	TSet<FString> Names;
	TSet<int32> Value4s;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJTacticStartInfoRow* Row = Table->FindRow<FLXJTacticStartInfoRow>(Pair.Key,
			TEXT("TacticStartInfoTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->TacticId))
		{
			++BadRowNames;
		}
		if (Row->Value3 != 8000)
		{
			++BadValue3;
		}
		if (Row->TacticIdCopy != Row->TacticId)
		{
			++BadIdCopy;
		}
		const FString ExpectedEffect = FString::Printf(TEXT("jin%02d_start.beff"),
			Row->TacticId - 1999);
		if (Row->StartEffect != ExpectedEffect)
		{
			++BadEffect;
		}
		int32 NonzeroPairs = 0;
		if (Row->PosX1 != 0 || Row->PosY1 != 0) { ++NonzeroPairs; }
		if (Row->PosX2 != 0 || Row->PosY2 != 0) { ++NonzeroPairs; }
		if (Row->PosX3 != 0 || Row->PosY3 != 0) { ++NonzeroPairs; }
		if (Row->PosX4 != 0 || Row->PosY4 != 0) { ++NonzeroPairs; }
		if (Row->PosX5 != 0 || Row->PosY5 != 0) { ++NonzeroPairs; }
		if (Row->PosX6 != 0 || Row->PosY6 != 0) { ++NonzeroPairs; }
		if (NonzeroPairs != Row->MemberCount - 1)
		{
			++BadNonzeroPairs;
		}
		switch (Row->MemberCount)
		{
		case 3: ++Count3; break;
		case 4: ++Count4; break;
		case 5: ++Count5; break;
		case 6: ++Count6; break;
		case 7: ++Count7; break;
		default: break;
		}
		switch (Row->Value5)
		{
		case 10: ++Value5_10; break;
		case 100: ++Value5_100; break;
		case 200: ++Value5_200; break;
		default: break;
		}
		TacticIds.Add(Row->TacticId);
		Names.Add(Row->DisplayName);
		Value4s.Add(Row->Value4);
	}
	TestEqual(TEXT("row names equal the decimal TacticId on all 17 rows"), BadRowNames, 0);
	TestEqual(TEXT("TacticIds cover 2000..2016"), TacticIds.Num(), 17);
	TestEqual(TEXT("Value3 is 8000 on all 17 rows"), BadValue3, 0);
	TestEqual(TEXT("TacticIdCopy equals TacticId on all 17 rows"), BadIdCopy, 0);
	TestEqual(TEXT("StartEffect is jin01..jin17_start.beff in TacticId order"), BadEffect, 0);
	TestEqual(TEXT("non-zero position pairs equal MemberCount-1 on all 17 rows"), BadNonzeroPairs, 0);
	TestEqual(TEXT("DisplayName has 17 distinct values"), Names.Num(), 17);
	TestEqual(TEXT("Value4 has 14 distinct values"), Value4s.Num(), 14);
	TestEqual(TEXT("MemberCount 3 count"), Count3, 7);
	TestEqual(TEXT("MemberCount 4 count"), Count4, 2);
	TestEqual(TEXT("MemberCount 5 count"), Count5, 2);
	TestEqual(TEXT("MemberCount 6 count"), Count6, 3);
	TestEqual(TEXT("MemberCount 7 count"), Count7, 3);
	TestEqual(TEXT("Value5 10 count"), Value5_10, 13);
	TestEqual(TEXT("Value5 100 count"), Value5_100, 1);
	TestEqual(TEXT("Value5 200 count"), Value5_200, 3);

	TestEqual(TEXT("TacticId 2000 exists"), Table->FindRow<FLXJTacticStartInfoRow>(
		FName(TEXT("2000")), TEXT("TacticStartInfoTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("TacticId 2016 exists"), Table->FindRow<FLXJTacticStartInfoRow>(
		FName(TEXT("2016")), TEXT("TacticStartInfoTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("TacticId 1999 is not a row"), Table->FindRow<FLXJTacticStartInfoRow>(
		FName(TEXT("1999")), TEXT("TacticStartInfoTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("TacticId 2017 is not a row"), Table->FindRow<FLXJTacticStartInfoRow>(
		FName(TEXT("2017")), TEXT("TacticStartInfoTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-639: the read-only reader returns the same contract, sorted by TacticId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTacticStartInfoReaderTest,
	"LingXuJie.TacticStartInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTacticStartInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJTacticStartInfoDef>& All = LXJTacticStartInfos::All();
	if (!TestEqual(TEXT("reader returns all 17 client rows"), All.Num(), 17))
	{
		return false;
	}
	TestEqual(TEXT("first row TacticId"), All[0].TacticId, 2000);
	TestEqual(TEXT("first row DisplayName"), All[0].DisplayName, FString(TEXT("\uc0bc\uc9c4\ubc95")));
	TestEqual(TEXT("first row MemberCount"), All[0].MemberCount, 3);
	TestEqual(TEXT("first row StartEffect"), All[0].StartEffect, FString(TEXT("jin01_start.beff")));
	TestEqual(TEXT("first row TacticIdCopy"), All[0].TacticIdCopy, 2000);
	TestEqual(TEXT("first row PosX1"), All[0].PosX1, 200);
	TestEqual(TEXT("first row PosY1"), All[0].PosY1, 200);
	TestEqual(TEXT("first row PosX2"), All[0].PosX2, -200);
	TestEqual(TEXT("first row PosY2"), All[0].PosY2, 200);
	TestEqual(TEXT("fifth row TacticId"), All[4].TacticId, 2004);
	TestEqual(TEXT("fifth row Value4"), All[4].Value4, 51);
	TestEqual(TEXT("fifth row PosX1"), All[4].PosX1, -150);
	TestEqual(TEXT("fifth row PosY3"), All[4].PosY3, 450);
	TestEqual(TEXT("last row TacticId"), All[16].TacticId, 2016);
	TestEqual(TEXT("last row DisplayName"), All[16].DisplayName, FString(TEXT("\uc9c4\ubb34\uce60\uc808\uc9c4")));
	TestEqual(TEXT("last row MemberCount"), All[16].MemberCount, 7);
	TestEqual(TEXT("last row Value4"), All[16].Value4, 295);
	TestEqual(TEXT("last row StartEffect"), All[16].StartEffect, FString(TEXT("jin17_start.beff")));
	TestEqual(TEXT("last row PosX5"), All[16].PosX5, -100);
	TestEqual(TEXT("last row PosY5"), All[16].PosY5, 200);
	TestEqual(TEXT("last row PosX6"), All[16].PosX6, -300);
	TestEqual(TEXT("last row PosY6"), All[16].PosY6, 200);

	int32 BadOrder = 0;
	int32 Unfindable = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		if (Index > 0 && All[Index - 1].TacticId >= All[Index].TacticId)
		{
			++BadOrder;
		}
		const FLXJTacticStartInfoDef* Found = LXJTacticStartInfos::FindByTacticId(All[Index].TacticId);
		if (!Found || Found->TacticId != All[Index].TacticId
			|| Found->DisplayName != All[Index].DisplayName
			|| Found->MemberCount != All[Index].MemberCount
			|| Found->Value4 != All[Index].Value4
			|| Found->StartEffect != All[Index].StartEffect
			|| Found->PosX1 != All[Index].PosX1 || Found->PosY6 != All[Index].PosY6)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("catalog is sorted ascending by TacticId"), BadOrder, 0);
	TestEqual(TEXT("FindByTacticId finds every catalog row"), Unfindable, 0);

	const FLXJTacticStartInfoDef* Row2013 = LXJTacticStartInfos::FindByTacticId(2013);
	if (TestNotNull(TEXT("TacticId 2013 exists"), Row2013))
	{
		TestEqual(TEXT("row 2013 DisplayName"), Row2013->DisplayName,
			FString(TEXT("\ud55c\ub9e4\uac80\uc9c4")));
		TestEqual(TEXT("row 2013 Value4"), Row2013->Value4, 0);
		TestEqual(TEXT("row 2013 Value5"), Row2013->Value5, 200);
		TestEqual(TEXT("row 2013 StartEffect"), Row2013->StartEffect, FString(TEXT("jin14_start.beff")));
	}
	TestNull(TEXT("TacticId 0 is not a row"), LXJTacticStartInfos::FindByTacticId(0));
	TestNull(TEXT("TacticId 1999 is not a row"), LXJTacticStartInfos::FindByTacticId(1999));
	TestNull(TEXT("TacticId 2017 is not a row"), LXJTacticStartInfos::FindByTacticId(2017));
	TestNull(TEXT("TacticId -1 is not a row"), LXJTacticStartInfos::FindByTacticId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
