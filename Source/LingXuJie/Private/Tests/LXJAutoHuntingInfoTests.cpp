#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJAutoHuntingInfo.h"
#include "LXJAutoHuntingInfoTable.h"
#include "Engine/DataTable.h"

// LXJ-641: the imported DataTable asset is the contract: the 18 active AutoHuntingInfo.bin rows
// (1 HEALING_SKILL + 17 BUFF_SKILL; the 3 commented-out '//#BUFF_SKILL' lines are not rows).
// Row name = Kind + '_' + decimal SkillIdx.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJAutoHuntingInfoTableTest,
	"LingXuJie.AutoHuntingInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJAutoHuntingInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_AutoHuntingInfo.DT_AutoHuntingInfo"));
	if (!TestNotNull(TEXT("auto hunting info table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 18 active AutoHuntingInfo.bin rows are present"),
		Table->GetRowMap().Num(), 18);

	struct FAnchor
	{
		const TCHAR* RowName;
		const TCHAR* Kind;
		int32 SkillIdx;
		int32 JinSkillIdx;
		int32 SelfTarget;
		const TCHAR* DisplayName;
	};
	const FAnchor Anchors[] = {
		{ TEXT("HEALING_SKILL_900"), TEXT("HEALING_SKILL"), 900, 910, -1,
			TEXT("\ud0dc\uccad\uc9c4\uae30") },
		{ TEXT("BUFF_SKILL_900"), TEXT("BUFF_SKILL"), 900, 910, 0,
			TEXT("\ud0dc\uccad\uc9c4\uae30") },
		{ TEXT("BUFF_SKILL_1100"), TEXT("BUFF_SKILL"), 1100, 1110, 1,
			TEXT("\ucca0\ud3ec\uc0bc") },
		{ TEXT("BUFF_SKILL_118"), TEXT("BUFF_SKILL"), 118, 0, 1,
			TEXT("\ubb34\ucd08\uac80") },
		{ TEXT("BUFF_SKILL_1203"), TEXT("BUFF_SKILL"), 1203, 0, 0,
			TEXT("\ucde8\uc2ec\ud30c") },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJAutoHuntingInfoRow* Row = Table->FindRow<FLXJAutoHuntingInfoRow>(
			FName(Anchor.RowName), TEXT("AutoHuntingInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s Kind"), *Tag), Row->Kind, FString(Anchor.Kind));
		TestEqual(*FString::Printf(TEXT("%s SkillIdx"), *Tag), Row->SkillIdx, Anchor.SkillIdx);
		TestEqual(*FString::Printf(TEXT("%s JinSkillIdx"), *Tag), Row->JinSkillIdx,
			Anchor.JinSkillIdx);
		TestEqual(*FString::Printf(TEXT("%s SelfTarget"), *Tag), Row->SelfTarget,
			Anchor.SelfTarget);
		TestEqual(*FString::Printf(TEXT("%s DisplayName"), *Tag), Row->DisplayName,
			FString(Anchor.DisplayName));
	}

	int32 BadRowNames = 0;
	int32 HealingCount = 0;
	int32 BuffCount = 0;
	int32 OtherKind = 0;
	int32 BadSelfTarget = 0;
	int32 SelfTarget0 = 0;
	int32 SelfTarget1 = 0;
	int32 SelfTargetAbsent = 0;
	int32 JinZero = 0;
	int32 JinNonZero = 0;
	int32 SkillIdx900 = 0;
	TSet<int32> SkillIdxs;
	TSet<FString> Names;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJAutoHuntingInfoRow* Row = Table->FindRow<FLXJAutoHuntingInfoRow>(Pair.Key,
			TEXT("AutoHuntingInfoTableTest"), false);
		if (!Row)
		{
			continue;
		}
		const FString ExpectedName = Row->Kind + TEXT("_") + FString::FromInt(Row->SkillIdx);
		if (!Pair.Key.ToString().Equals(ExpectedName, ESearchCase::CaseSensitive))
		{
			++BadRowNames;
		}
		if (Row->Kind == TEXT("HEALING_SKILL"))
		{
			++HealingCount;
		}
		else if (Row->Kind == TEXT("BUFF_SKILL"))
		{
			++BuffCount;
		}
		else
		{
			++OtherKind;
		}
		if (Row->SelfTarget == 0)
		{
			++SelfTarget0;
		}
		else if (Row->SelfTarget == 1)
		{
			++SelfTarget1;
		}
		else if (Row->SelfTarget == -1)
		{
			++SelfTargetAbsent;
		}
		else
		{
			++BadSelfTarget;
		}
		if (Row->Kind == TEXT("HEALING_SKILL") && Row->SelfTarget != -1)
		{
			++BadSelfTarget;
		}
		if (Row->Kind == TEXT("BUFF_SKILL") && Row->SelfTarget != 0 && Row->SelfTarget != 1)
		{
			++BadSelfTarget;
		}
		if (Row->JinSkillIdx == 0)
		{
			++JinZero;
		}
		else
		{
			++JinNonZero;
		}
		if (Row->SkillIdx == 900)
		{
			++SkillIdx900;
		}
		SkillIdxs.Add(Row->SkillIdx);
		Names.Add(Row->DisplayName);
	}
	TestEqual(TEXT("row names equal Kind_SkillIdx on all 18 rows"), BadRowNames, 0);
	TestEqual(TEXT("HEALING_SKILL row count"), HealingCount, 1);
	TestEqual(TEXT("BUFF_SKILL row count"), BuffCount, 17);
	TestEqual(TEXT("no other Kind token exists"), OtherKind, 0);
	TestEqual(TEXT("SelfTarget 0 count"), SelfTarget0, 5);
	TestEqual(TEXT("SelfTarget 1 count"), SelfTarget1, 12);
	TestEqual(TEXT("SelfTarget -1 (absent) count"), SelfTargetAbsent, 1);
	TestEqual(TEXT("SelfTarget outside the measured set"), BadSelfTarget, 0);
	TestEqual(TEXT("JinSkillIdx zero count"), JinZero, 8);
	TestEqual(TEXT("JinSkillIdx non-zero count"), JinNonZero, 10);
	TestEqual(TEXT("SkillIdx 900 appears twice"), SkillIdx900, 2);
	TestEqual(TEXT("SkillIdx has 17 distinct values"), SkillIdxs.Num(), 17);
	TestEqual(TEXT("DisplayName has 17 distinct values"), Names.Num(), 17);

	TestEqual(TEXT("BUFF_SKILL_118 exists"), Table->FindRow<FLXJAutoHuntingInfoRow>(
		FName(TEXT("BUFF_SKILL_118")), TEXT("AutoHuntingInfoTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("BUFF_SKILL_1203 exists"), Table->FindRow<FLXJAutoHuntingInfoRow>(
		FName(TEXT("BUFF_SKILL_1203")), TEXT("AutoHuntingInfoTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("commented-out BUFF_SKILL_1113 is not a row"),
		Table->FindRow<FLXJAutoHuntingInfoRow>(FName(TEXT("BUFF_SKILL_1113")),
			TEXT("AutoHuntingInfoTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("commented-out BUFF_SKILL_1200 is not a row"),
		Table->FindRow<FLXJAutoHuntingInfoRow>(FName(TEXT("BUFF_SKILL_1200")),
			TEXT("AutoHuntingInfoTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("commented-out BUFF_SKILL_1201 is not a row"),
		Table->FindRow<FLXJAutoHuntingInfoRow>(FName(TEXT("BUFF_SKILL_1201")),
			TEXT("AutoHuntingInfoTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("HEALING_SKILL_901 is not a row"),
		Table->FindRow<FLXJAutoHuntingInfoRow>(FName(TEXT("HEALING_SKILL_901")),
			TEXT("AutoHuntingInfoTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-641: the read-only reader returns the same contract (HEALING first, then BUFF by SkillIdx).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJAutoHuntingInfoReaderTest,
	"LingXuJie.AutoHuntingInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJAutoHuntingInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJAutoHuntingInfoDef>& All = LXJAutoHuntingInfos::All();
	if (!TestEqual(TEXT("reader returns all 18 active client rows"), All.Num(), 18))
	{
		return false;
	}
	TestEqual(TEXT("first row RowName"), All[0].RowName, FString(TEXT("HEALING_SKILL_900")));
	TestEqual(TEXT("first row Kind"), All[0].Kind, FString(TEXT("HEALING_SKILL")));
	TestEqual(TEXT("first row SkillIdx"), All[0].SkillIdx, 900);
	TestEqual(TEXT("first row JinSkillIdx"), All[0].JinSkillIdx, 910);
	TestEqual(TEXT("first row SelfTarget is the absent sentinel"), All[0].SelfTarget, -1);
	TestEqual(TEXT("first row DisplayName"), All[0].DisplayName,
		FString(TEXT("\ud0dc\uccad\uc9c4\uae30")));
	TestEqual(TEXT("second row RowName"), All[1].RowName, FString(TEXT("BUFF_SKILL_118")));
	TestEqual(TEXT("second row JinSkillIdx"), All[1].JinSkillIdx, 0);
	TestEqual(TEXT("second row SelfTarget"), All[1].SelfTarget, 1);
	TestEqual(TEXT("second row DisplayName"), All[1].DisplayName,
		FString(TEXT("\ubb34\ucd08\uac80")));
	TestEqual(TEXT("last row RowName"), All[17].RowName, FString(TEXT("BUFF_SKILL_1203")));
	TestEqual(TEXT("last row Kind"), All[17].Kind, FString(TEXT("BUFF_SKILL")));
	TestEqual(TEXT("last row SkillIdx"), All[17].SkillIdx, 1203);
	TestEqual(TEXT("last row JinSkillIdx"), All[17].JinSkillIdx, 0);
	TestEqual(TEXT("last row SelfTarget"), All[17].SelfTarget, 0);
	TestEqual(TEXT("last row DisplayName"), All[17].DisplayName,
		FString(TEXT("\ucde8\uc2ec\ud30c")));

	int32 BadOrder = 0;
	int32 Unfindable = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		const FLXJAutoHuntingInfoDef& Def = All[Index];
		if (Index == 0)
		{
			if (Def.Kind != TEXT("HEALING_SKILL"))
			{
				++BadOrder;
			}
		}
		else
		{
			if (Def.Kind != TEXT("BUFF_SKILL"))
			{
				++BadOrder;
			}
			if (All[Index - 1].Kind == TEXT("BUFF_SKILL")
				&& All[Index - 1].SkillIdx >= Def.SkillIdx)
			{
				++BadOrder;
			}
		}
		const FLXJAutoHuntingInfoDef* Found = LXJAutoHuntingInfos::FindByRowName(Def.RowName);
		if (!Found || Found->RowName != Def.RowName || Found->Kind != Def.Kind
			|| Found->SkillIdx != Def.SkillIdx || Found->JinSkillIdx != Def.JinSkillIdx
			|| Found->SelfTarget != Def.SelfTarget || Found->DisplayName != Def.DisplayName)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("catalog is HEALING first then BUFF ascending by SkillIdx"), BadOrder, 0);
	TestEqual(TEXT("FindByRowName finds every catalog row"), Unfindable, 0);

	const FLXJAutoHuntingInfoDef* Row900 = LXJAutoHuntingInfos::FindByRowName(
		TEXT("BUFF_SKILL_900"));
	if (TestNotNull(TEXT("BUFF_SKILL_900 exists"), Row900))
	{
		TestEqual(TEXT("BUFF_SKILL_900 JinSkillIdx"), Row900->JinSkillIdx, 910);
		TestEqual(TEXT("BUFF_SKILL_900 SelfTarget"), Row900->SelfTarget, 0);
		TestEqual(TEXT("BUFF_SKILL_900 DisplayName"), Row900->DisplayName,
			FString(TEXT("\ud0dc\uccad\uc9c4\uae30")));
	}
	const FLXJAutoHuntingInfoDef* Row1100 = LXJAutoHuntingInfos::FindByRowName(
		TEXT("BUFF_SKILL_1100"));
	if (TestNotNull(TEXT("BUFF_SKILL_1100 exists"), Row1100))
	{
		TestEqual(TEXT("BUFF_SKILL_1100 JinSkillIdx"), Row1100->JinSkillIdx, 1110);
		TestEqual(TEXT("BUFF_SKILL_1100 SelfTarget"), Row1100->SelfTarget, 1);
		TestEqual(TEXT("BUFF_SKILL_1100 DisplayName"), Row1100->DisplayName,
			FString(TEXT("\ucca0\ud3ec\uc0bc")));
	}
	// Case-sensitive lookup: UDataTable row names are FNames (case-insensitive) but the reader's
	// contract keeps literal case (lesson L176 / LXJ-632).
	TestNull(TEXT("lower-case healing_skill_900 is not a row"),
		LXJAutoHuntingInfos::FindByRowName(TEXT("healing_skill_900")));
	TestNull(TEXT("commented-out BUFF_SKILL_1113 is not a row"),
		LXJAutoHuntingInfos::FindByRowName(TEXT("BUFF_SKILL_1113")));
	TestNull(TEXT("BUFF_SKILL_1200 is not a row"),
		LXJAutoHuntingInfos::FindByRowName(TEXT("BUFF_SKILL_1200")));
	TestNull(TEXT("HEALING_SKILL_901 is not a row"),
		LXJAutoHuntingInfos::FindByRowName(TEXT("HEALING_SKILL_901")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
