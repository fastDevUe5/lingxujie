#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJTowerOfHonorInfo.h"
#include "LXJTowerOfHonorInfoTable.h"
#include "Engine/DataTable.h"

// LXJ-642: the imported DataTable asset is the contract: the 120 directive rows of
// TowerOfHonorInfo.bin (8 sections: FLOOR_MAX 1, PLAYER_MAX_PER_FLOOR 1, TIMES 1, START_TIME 6,
// GROUP 3, REVIVAL_POINT 8, RESULT_REWARD 50, RANKING_REWARD 50). The 8 header comments and 7
// blank lines are not rows. Row name = section for single-row sections, SECTION_Index otherwise.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTowerOfHonorInfoTableTest,
	"LingXuJie.TowerOfHonorInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

namespace
{
	int32 TowerOfHonorInt(const FLXJTowerOfHonorInfoRow& Row, const TCHAR* Column)
	{
		if (FCString::Strcmp(Column, TEXT("FloorMax")) == 0) { return Row.FloorMax; }
		if (FCString::Strcmp(Column, TEXT("PlayerMaxPerFloor")) == 0) { return Row.PlayerMaxPerFloor; }
		if (FCString::Strcmp(Column, TEXT("PrepMinutes")) == 0) { return Row.PrepMinutes; }
		if (FCString::Strcmp(Column, TEXT("BattleMinutes")) == 0) { return Row.BattleMinutes; }
		if (FCString::Strcmp(Column, TEXT("ResultMinutes")) == 0) { return Row.ResultMinutes; }
		if (FCString::Strcmp(Column, TEXT("EarlyEndMinutes")) == 0) { return Row.EarlyEndMinutes; }
		if (FCString::Strcmp(Column, TEXT("StartDay")) == 0) { return Row.StartDay; }
		if (FCString::Strcmp(Column, TEXT("StartHour")) == 0) { return Row.StartHour; }
		if (FCString::Strcmp(Column, TEXT("StartMinute")) == 0) { return Row.StartMinute; }
		if (FCString::Strcmp(Column, TEXT("GroupNo")) == 0) { return Row.GroupNo; }
		if (FCString::Strcmp(Column, TEXT("MapNo")) == 0) { return Row.MapNo; }
		if (FCString::Strcmp(Column, TEXT("EntryMapMoveNo")) == 0) { return Row.EntryMapMoveNo; }
		if (FCString::Strcmp(Column, TEXT("RevivalX")) == 0) { return Row.RevivalX; }
		if (FCString::Strcmp(Column, TEXT("RevivalZ")) == 0) { return Row.RevivalZ; }
		if (FCString::Strcmp(Column, TEXT("Floor")) == 0) { return Row.Floor; }
		if (FCString::Strcmp(Column, TEXT("KeyRewardItemId")) == 0) { return Row.KeyRewardItemId; }
		if (FCString::Strcmp(Column, TEXT("KeyRewardItemCount")) == 0) { return Row.KeyRewardItemCount; }
		if (FCString::Strcmp(Column, TEXT("KillRewardItemId")) == 0) { return Row.KillRewardItemId; }
		if (FCString::Strcmp(Column, TEXT("KillRewardItemCount")) == 0) { return Row.KillRewardItemCount; }
		if (FCString::Strcmp(Column, TEXT("JoinRewardItemId")) == 0) { return Row.JoinRewardItemId; }
		if (FCString::Strcmp(Column, TEXT("JoinRewardItemCount")) == 0) { return Row.JoinRewardItemCount; }
		return 0;
	}
}

bool FLXJTowerOfHonorInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_TowerOfHonorInfo.DT_TowerOfHonorInfo"));
	if (!TestNotNull(TEXT("tower of honor info table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 120 TowerOfHonorInfo.bin directive rows are present"),
		Table->GetRowMap().Num(), 120);

	struct FAnchorInt
	{
		const TCHAR* Column;
		int32 Value;
	};
	struct FAnchor
	{
		const TCHAR* RowName;
		const TCHAR* Section;
		const FAnchorInt* Ints;
		int32 NumInts;
	};
	const FAnchorInt FloorMaxInts[] = { { TEXT("FloorMax"), 50 } };
	const FAnchorInt TimesInts[] = { { TEXT("PrepMinutes"), 5 }, { TEXT("BattleMinutes"), 20 },
		{ TEXT("ResultMinutes"), 5 }, { TEXT("EarlyEndMinutes"), 2 } };
	const FAnchorInt Group2Ints[] = { { TEXT("GroupNo"), 2 }, { TEXT("MapNo"), 241 },
		{ TEXT("EntryMapMoveNo"), 1311 } };
	const FAnchorInt Ranking50Ints[] = { { TEXT("Floor"), 50 },
		{ TEXT("Rank1ItemId"), 59234 }, { TEXT("Rank1Count"), 5 },
		{ TEXT("Rank2ItemId"), 59234 }, { TEXT("Rank2Count"), 3 },
		{ TEXT("Rank3ItemId"), 59234 }, { TEXT("Rank3Count"), 1 } };
	const FAnchor Anchors[] = {
		{ TEXT("FLOOR_MAX"), TEXT("FLOOR_MAX"), FloorMaxInts, 1 },
		{ TEXT("TIMES"), TEXT("TIMES"), TimesInts, 4 },
		{ TEXT("GROUP_2"), TEXT("GROUP"), Group2Ints, 3 },
		{ TEXT("RANKING_REWARD_50"), TEXT("RANKING_REWARD"), Ranking50Ints, 7 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJTowerOfHonorInfoRow* Row = Table->FindRow<FLXJTowerOfHonorInfoRow>(
			FName(Anchor.RowName), TEXT("TowerOfHonorInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s Section"), Anchor.RowName), Row->Section,
			FString(Anchor.Section));
		for (int32 Index = 0; Index < Anchor.NumInts; ++Index)
		{
			const FAnchorInt& Int = Anchor.Ints[Index];
			int32 Value = 0;
			if (FCString::Strcmp(Int.Column, TEXT("GroupNo")) == 0) { Value = Row->GroupNo; }
			else if (FCString::Strcmp(Int.Column, TEXT("MapNo")) == 0) { Value = Row->MapNo; }
			else if (FCString::Strcmp(Int.Column, TEXT("EntryMapMoveNo")) == 0) { Value = Row->EntryMapMoveNo; }
			else if (FCString::Strcmp(Int.Column, TEXT("Floor")) == 0) { Value = Row->Floor; }
			else if (FCString::Strcmp(Int.Column, TEXT("Rank1ItemId")) == 0) { Value = Row->Rank1ItemId; }
			else if (FCString::Strcmp(Int.Column, TEXT("Rank1Count")) == 0) { Value = Row->Rank1Count; }
			else if (FCString::Strcmp(Int.Column, TEXT("Rank2ItemId")) == 0) { Value = Row->Rank2ItemId; }
			else if (FCString::Strcmp(Int.Column, TEXT("Rank2Count")) == 0) { Value = Row->Rank2Count; }
			else if (FCString::Strcmp(Int.Column, TEXT("Rank3ItemId")) == 0) { Value = Row->Rank3ItemId; }
			else if (FCString::Strcmp(Int.Column, TEXT("Rank3Count")) == 0) { Value = Row->Rank3Count; }
			else { Value = TowerOfHonorInt(*Row, Int.Column); }
			TestEqual(*FString::Printf(TEXT("row %s %s"), Anchor.RowName, Int.Column),
				Value, Int.Value);
		}
	}

	int32 SectionCount[8] = { 0, 0, 0, 0, 0, 0, 0, 0 };
	int32 BadSection = 0;
	int32 BadRowName = 0;
	int32 ResultBad = 0;
	int32 RankingBad = 0;
	int32 GroupBad = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJTowerOfHonorInfoRow* Row = Table->FindRow<FLXJTowerOfHonorInfoRow>(Pair.Key,
			TEXT("TowerOfHonorInfoTableTest"), false);
		if (!Row)
		{
			continue;
		}
		const FString& Section = Row->Section;
		int32 SectionIndex = INDEX_NONE;
		if (Section == TEXT("FLOOR_MAX")) { SectionIndex = 0; }
		else if (Section == TEXT("PLAYER_MAX_PER_FLOOR")) { SectionIndex = 1; }
		else if (Section == TEXT("TIMES")) { SectionIndex = 2; }
		else if (Section == TEXT("START_TIME")) { SectionIndex = 3; }
		else if (Section == TEXT("GROUP")) { SectionIndex = 4; }
		else if (Section == TEXT("REVIVAL_POINT")) { SectionIndex = 5; }
		else if (Section == TEXT("RESULT_REWARD")) { SectionIndex = 6; }
		else if (Section == TEXT("RANKING_REWARD")) { SectionIndex = 7; }
		if (SectionIndex == INDEX_NONE)
		{
			++BadSection;
		}
		else
		{
			++SectionCount[SectionIndex];
		}
		const FString RowName = Pair.Key.ToString();
		if (SectionIndex >= 0 && SectionIndex <= 2)
		{
			if (!RowName.Equals(Section, ESearchCase::CaseSensitive))
			{
				++BadRowName;
			}
		}
		else if (!RowName.StartsWith(Section + TEXT("_"), ESearchCase::CaseSensitive))
		{
			++BadRowName;
		}
		if (Section == TEXT("RESULT_REWARD"))
		{
			if (Row->KeyRewardItemId != 61868 || Row->KeyRewardItemCount != 1
				|| Row->KillRewardItemId != 61868 || Row->KillRewardItemCount != 1
				|| Row->JoinRewardItemId != 61868 || Row->JoinRewardItemCount != 1)
			{
				++ResultBad;
			}
		}
		if (Section == TEXT("RANKING_REWARD"))
		{
			const int32 ExpectedId = Row->Floor <= 9 ? 59235
				: (Row->Floor <= 19 ? 59235 : (Row->Floor <= 39 ? 59233 : 59234));
			const int32 LeadCount = Row->Floor <= 9 ? 3
				: (Row->Floor <= 19 ? 5 : 5);
			const int32 SecondCount = Row->Floor <= 9 ? 2 : 3;
			const int32 ThirdCount = 1;
			if (Row->Rank1ItemId != ExpectedId || Row->Rank1Count != LeadCount
				|| Row->Rank2ItemId != ExpectedId || Row->Rank2Count != SecondCount
				|| Row->Rank3ItemId != ExpectedId || Row->Rank3Count != ThirdCount)
			{
				++RankingBad;
			}
		}
		if (Section == TEXT("GROUP"))
		{
			if (Row->GroupNo != 1 && Row->GroupNo != 2 && Row->GroupNo != 3)
			{
				++GroupBad;
			}
		}
	}
	TestEqual(TEXT("unknown Section rows"), BadSection, 0);
	TestEqual(TEXT("FLOOR_MAX rows"), SectionCount[0], 1);
	TestEqual(TEXT("PLAYER_MAX_PER_FLOOR rows"), SectionCount[1], 1);
	TestEqual(TEXT("TIMES rows"), SectionCount[2], 1);
	TestEqual(TEXT("START_TIME rows"), SectionCount[3], 6);
	TestEqual(TEXT("GROUP rows"), SectionCount[4], 3);
	TestEqual(TEXT("REVIVAL_POINT rows"), SectionCount[5], 8);
	TestEqual(TEXT("RESULT_REWARD rows"), SectionCount[6], 50);
	TestEqual(TEXT("RANKING_REWARD rows"), SectionCount[7], 50);
	TestEqual(TEXT("row names follow section / SECTION_Index"), BadRowName, 0);
	TestEqual(TEXT("RESULT_REWARD reward pairs are 61868 x 3"), ResultBad, 0);
	TestEqual(TEXT("RANKING_REWARD top-3 pair is section-consistent"), RankingBad, 0);
	TestEqual(TEXT("GROUP rows carry GroupNo 1..3"), GroupBad, 0);

	const FLXJTowerOfHonorInfoRow* FloorMaxRow = Table->FindRow<FLXJTowerOfHonorInfoRow>(
		FName(TEXT("FLOOR_MAX")), TEXT("TowerOfHonorInfoTableTest"), false);
	if (FloorMaxRow)
	{
		TestEqual(TEXT("FLOOR_MAX sentinel on unset Floor"), FloorMaxRow->Floor, -1);
		TestEqual(TEXT("FLOOR_MAX sentinel on unset Rank20Count"), FloorMaxRow->Rank20Count, -1);
	}
	const FLXJTowerOfHonorInfoRow* Group1 = Table->FindRow<FLXJTowerOfHonorInfoRow>(
		FName(TEXT("GROUP_1")), TEXT("TowerOfHonorInfoTableTest"), false);
	if (Group1)
	{
		TestEqual(TEXT("GROUP_1 MapNo"), Group1->MapNo, 240);
		TestEqual(TEXT("GROUP_1 EntryMapMoveNo"), Group1->EntryMapMoveNo, 1310);
		TestEqual(TEXT("GROUP_1 Floor1"), Group1->Floor1, 1);
		TestEqual(TEXT("GROUP_1 Floor17"), Group1->Floor17, 49);
		TestEqual(TEXT("GROUP_1 Floor18 literal zero"), Group1->Floor18, 0);
		TestEqual(TEXT("GROUP_1 Floor19 literal zero"), Group1->Floor19, 0);
		TestEqual(TEXT("GROUP_1 Floor20 literal zero"), Group1->Floor20, 0);
	}
	const FLXJTowerOfHonorInfoRow* Group3 = Table->FindRow<FLXJTowerOfHonorInfoRow>(
		FName(TEXT("GROUP_3")), TEXT("TowerOfHonorInfoTableTest"), false);
	if (Group3)
	{
		TestEqual(TEXT("GROUP_3 Floor16"), Group3->Floor16, 48);
		TestEqual(TEXT("GROUP_3 Floor17 literal zero"), Group3->Floor17, 0);
		TestEqual(TEXT("GROUP_3 Floor20 literal zero"), Group3->Floor20, 0);
	}
	const FLXJTowerOfHonorInfoRow* Ranking1 = Table->FindRow<FLXJTowerOfHonorInfoRow>(
		FName(TEXT("RANKING_REWARD_1")), TEXT("TowerOfHonorInfoTableTest"), false);
	if (Ranking1)
	{
		TestEqual(TEXT("RANKING_REWARD_1 Rank4ItemId"), Ranking1->Rank4ItemId, 59241);
		TestEqual(TEXT("RANKING_REWARD_1 Rank4Count"), Ranking1->Rank4Count, 10);
		TestEqual(TEXT("RANKING_REWARD_1 Rank10ItemId"), Ranking1->Rank10ItemId, 59241);
		TestEqual(TEXT("RANKING_REWARD_1 Rank10Count"), Ranking1->Rank10Count, 1);
		TestEqual(TEXT("RANKING_REWARD_1 Rank11ItemId literal zero"), Ranking1->Rank11ItemId, 0);
		TestEqual(TEXT("RANKING_REWARD_1 Rank11Count literal zero"), Ranking1->Rank11Count, 0);
		TestEqual(TEXT("RANKING_REWARD_1 Rank20ItemId literal zero"), Ranking1->Rank20ItemId, 0);
		TestEqual(TEXT("RANKING_REWARD_1 Rank20Count literal zero"), Ranking1->Rank20Count, 0);
	}
	const FLXJTowerOfHonorInfoRow* Ranking20 = Table->FindRow<FLXJTowerOfHonorInfoRow>(
		FName(TEXT("RANKING_REWARD_20")), TEXT("TowerOfHonorInfoTableTest"), false);
	if (Ranking20)
	{
		TestEqual(TEXT("RANKING_REWARD_20 Rank1ItemId"), Ranking20->Rank1ItemId, 59233);
		TestEqual(TEXT("RANKING_REWARD_20 Rank1Count"), Ranking20->Rank1Count, 5);
		TestEqual(TEXT("RANKING_REWARD_20 Rank2ItemId"), Ranking20->Rank2ItemId, 59233);
		TestEqual(TEXT("RANKING_REWARD_20 Rank2Count"), Ranking20->Rank2Count, 3);
		TestEqual(TEXT("RANKING_REWARD_20 Rank3ItemId"), Ranking20->Rank3ItemId, 59233);
		TestEqual(TEXT("RANKING_REWARD_20 Rank3Count"), Ranking20->Rank3Count, 1);
	}
	const FLXJTowerOfHonorInfoRow* Ranking40 = Table->FindRow<FLXJTowerOfHonorInfoRow>(
		FName(TEXT("RANKING_REWARD_40")), TEXT("TowerOfHonorInfoTableTest"), false);
	if (Ranking40)
	{
		TestEqual(TEXT("RANKING_REWARD_40 Rank1ItemId"), Ranking40->Rank1ItemId, 59234);
		TestEqual(TEXT("RANKING_REWARD_40 Rank1Count"), Ranking40->Rank1Count, 5);
	}
	const FLXJTowerOfHonorInfoRow* Ranking10 = Table->FindRow<FLXJTowerOfHonorInfoRow>(
		FName(TEXT("RANKING_REWARD_10")), TEXT("TowerOfHonorInfoTableTest"), false);
	if (Ranking10)
	{
		TestEqual(TEXT("RANKING_REWARD_10 Rank1ItemId"), Ranking10->Rank1ItemId, 59235);
		TestEqual(TEXT("RANKING_REWARD_10 Rank1Count"), Ranking10->Rank1Count, 5);
		TestEqual(TEXT("RANKING_REWARD_10 Rank4ItemId"), Ranking10->Rank4ItemId, 59241);
		TestEqual(TEXT("RANKING_REWARD_10 Rank4Count"), Ranking10->Rank4Count, 10);
		TestEqual(TEXT("RANKING_REWARD_10 Rank5Count"), Ranking10->Rank5Count, 8);
		TestEqual(TEXT("RANKING_REWARD_10 Rank6Count"), Ranking10->Rank6Count, 5);
		TestEqual(TEXT("RANKING_REWARD_10 Rank7Count"), Ranking10->Rank7Count, 4);
		TestEqual(TEXT("RANKING_REWARD_10 Rank8Count"), Ranking10->Rank8Count, 3);
		TestEqual(TEXT("RANKING_REWARD_10 Rank9Count"), Ranking10->Rank9Count, 2);
		TestEqual(TEXT("RANKING_REWARD_10 Rank10Count"), Ranking10->Rank10Count, 1);
		TestEqual(TEXT("RANKING_REWARD_10 Rank11ItemId literal zero"), Ranking10->Rank11ItemId, 0);
		TestEqual(TEXT("RANKING_REWARD_10 Rank11Count literal zero"), Ranking10->Rank11Count, 0);
		TestEqual(TEXT("RANKING_REWARD_10 Rank20ItemId literal zero"), Ranking10->Rank20ItemId, 0);
		TestEqual(TEXT("RANKING_REWARD_10 Rank20Count literal zero"), Ranking10->Rank20Count, 0);
	}
	TestEqual(TEXT("START_TIME_7 is not a row"),
		Table->FindRow<FLXJTowerOfHonorInfoRow>(FName(TEXT("START_TIME_7")),
			TEXT("TowerOfHonorInfoTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("RANKING_REWARD_51 is not a row"),
		Table->FindRow<FLXJTowerOfHonorInfoRow>(FName(TEXT("RANKING_REWARD_51")),
			TEXT("TowerOfHonorInfoTableTest"), false) != nullptr ? 1 : 0, 0);
	return true;
}

// LXJ-642: the read-only reader returns the same contract in directive order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTowerOfHonorInfoReaderTest,
	"LingXuJie.TowerOfHonorInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTowerOfHonorInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJTowerOfHonorInfoDef>& All = LXJTowerOfHonorInfos::All();
	if (!TestEqual(TEXT("reader returns all 120 directive rows"), All.Num(), 120))
	{
		return false;
	}
	TestEqual(TEXT("row 0 is FLOOR_MAX"), All[0].RowName, FString(TEXT("FLOOR_MAX")));
	TestEqual(TEXT("row 0 FloorMax"), All[0].FloorMax, 50);
	TestEqual(TEXT("row 1 is PLAYER_MAX_PER_FLOOR"), All[1].RowName,
		FString(TEXT("PLAYER_MAX_PER_FLOOR")));
	TestEqual(TEXT("row 1 PlayerMaxPerFloor"), All[1].PlayerMaxPerFloor, 50);
	TestEqual(TEXT("row 2 is TIMES"), All[2].RowName, FString(TEXT("TIMES")));
	TestEqual(TEXT("row 3 is START_TIME_1"), All[3].RowName, FString(TEXT("START_TIME_1")));
	TestEqual(TEXT("row 3 StartDay"), All[3].StartDay, 1);
	TestEqual(TEXT("row 8 is START_TIME_6"), All[8].RowName, FString(TEXT("START_TIME_6")));
	TestEqual(TEXT("row 8 StartDay"), All[8].StartDay, 6);
	TestEqual(TEXT("row 9 is GROUP_1"), All[9].RowName, FString(TEXT("GROUP_1")));
	TestEqual(TEXT("row 11 is GROUP_3"), All[11].RowName, FString(TEXT("GROUP_3")));
	TestEqual(TEXT("row 12 is REVIVAL_POINT_1"), All[12].RowName, FString(TEXT("REVIVAL_POINT_1")));
	TestEqual(TEXT("row 12 RevivalX"), All[12].RevivalX, 12300);
	TestEqual(TEXT("row 12 RevivalZ"), All[12].RevivalZ, 18300);
	TestEqual(TEXT("row 19 is REVIVAL_POINT_8"), All[19].RowName, FString(TEXT("REVIVAL_POINT_8")));
	TestEqual(TEXT("row 19 RevivalX"), All[19].RevivalX, 9150);
	TestEqual(TEXT("row 19 RevivalZ"), All[19].RevivalZ, 15500);
	TestEqual(TEXT("row 20 is RESULT_REWARD_1"), All[20].RowName, FString(TEXT("RESULT_REWARD_1")));
	TestEqual(TEXT("row 20 Floor"), All[20].Floor, 1);
	TestEqual(TEXT("row 20 KeyRewardItemId"), All[20].KeyRewardItemId, 61868);
	TestEqual(TEXT("row 25 is RESULT_REWARD_6"), All[25].RowName, FString(TEXT("RESULT_REWARD_6")));
	TestEqual(TEXT("row 69 is RESULT_REWARD_50"), All[69].RowName, FString(TEXT("RESULT_REWARD_50")));
	TestEqual(TEXT("row 69 Floor"), All[69].Floor, 50);
	TestEqual(TEXT("row 70 is RANKING_REWARD_1"), All[70].RowName, FString(TEXT("RANKING_REWARD_1")));
	TestEqual(TEXT("row 70 Floor"), All[70].Floor, 1);
	TestEqual(TEXT("row 70 Rank1ItemId"), All[70].Rank1ItemId, 59235);
	TestEqual(TEXT("row 70 Rank1Count"), All[70].Rank1Count, 3);
	TestEqual(TEXT("row 119 is RANKING_REWARD_50"), All[119].RowName,
		FString(TEXT("RANKING_REWARD_50")));
	TestEqual(TEXT("row 119 Floor"), All[119].Floor, 50);
	TestEqual(TEXT("row 119 Rank1ItemId"), All[119].Rank1ItemId, 59234);

	int32 Unfindable = 0;
	int32 BadOrder = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		const FLXJTowerOfHonorInfoDef& Def = All[Index];
		const FLXJTowerOfHonorInfoDef* Found = LXJTowerOfHonorInfos::FindByRowName(Def.RowName);
		if (!Found || Found->RowName != Def.RowName || Found->Section != Def.Section
			|| Found->FloorMax != Def.FloorMax || Found->Floor != Def.Floor
			|| Found->MapNo != Def.MapNo || Found->Rank1ItemId != Def.Rank1ItemId
			|| Found->Rank20Count != Def.Rank20Count)
		{
			++Unfindable;
		}
		if (Index > 0 && All[Index - 1].Section == Def.Section)
		{
			if (Index > 0 && All[Index - 1].RowName == Def.RowName)
			{
				++BadOrder;
			}
		}
	}
	TestEqual(TEXT("FindByRowName finds every catalog row"), Unfindable, 0);
	TestEqual(TEXT("catalog has no duplicate row names"), BadOrder, 0);

	TestNull(TEXT("lower-case floor_max is not a row"),
		LXJTowerOfHonorInfos::FindByRowName(TEXT("floor_max")));
	TestNull(TEXT("lower-case ranking_reward_50 is not a row"),
		LXJTowerOfHonorInfos::FindByRowName(TEXT("ranking_reward_50")));
	TestNull(TEXT("START_TIME_7 is not a row"),
		LXJTowerOfHonorInfos::FindByRowName(TEXT("START_TIME_7")));
	TestNull(TEXT("RANKING_REWARD_51 is not a row"),
		LXJTowerOfHonorInfos::FindByRowName(TEXT("RANKING_REWARD_51")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
