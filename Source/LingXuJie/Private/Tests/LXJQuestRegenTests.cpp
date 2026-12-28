#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJQuestRegen.h"
#include "LXJQuestRegenTable.h"
#include "LXJMonsterTable.h"
#include "Engine/DataTable.h"

// LXJ-630: the imported DataTable asset is the contract: the 16 client QuestRegen.bin blocks
// (128 lines = 16 x 8; Regentype 1..16 is the row name; Condition/MonsterArg/MonsterId/Radius/
// OnePosX/OnePosY/PosType/PosX/PosY/PosTail are the literal directive values).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJQuestRegenTableTest,
	"LingXuJie.QuestRegen.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJQuestRegenTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_QuestRegen.DT_QuestRegen"));
	if (!TestNotNull(TEXT("quest regen table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 16 client QuestRegen.bin blocks are present"),
		Table->GetRowMap().Num(), 16);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 Regentype;
		int32 MonsterId;
		int32 Radius;
		const TCHAR* OnePosX;
		const TCHAR* OnePosY;
	};
	const FAnchor Anchors[] = {
		{ TEXT("1"), 1, 163, 10, TEXT("2628.10"), TEXT("2729.10") },
		{ TEXT("2"), 2, 162, 10, TEXT("10419.97"), TEXT("2791.87") },
		{ TEXT("3"), 3, 164, 10, TEXT("2628.10"), TEXT("2729.10") },
		{ TEXT("4"), 4, 165, 10, TEXT("10419.97"), TEXT("2791.87") },
		{ TEXT("5"), 5, 179, 10, TEXT("2628.10"), TEXT("2729.10") },
		{ TEXT("6"), 6, 180, 10, TEXT("2628.10"), TEXT("2729.10") },
		{ TEXT("7"), 7, 179, 10, TEXT("10419.97"), TEXT("2791.87") },
		{ TEXT("8"), 8, 180, 10, TEXT("10419.97"), TEXT("2791.87") },
		{ TEXT("9"), 9, 399, 5, TEXT("4600.10"), TEXT("5300.10") },
		{ TEXT("10"), 10, 399, 5, TEXT("5100.10"), TEXT("5000.10") },
		{ TEXT("11"), 11, 399, 5, TEXT("5000.10"), TEXT("3800.10") },
		{ TEXT("12"), 12, 400, 5, TEXT("4300.10"), TEXT("3500.10") },
		{ TEXT("13"), 13, 400, 5, TEXT("3600.10"), TEXT("3600.10") },
		{ TEXT("14"), 14, 400, 5, TEXT("3300.10"), TEXT("4400.10") },
		{ TEXT("15"), 15, 400, 5, TEXT("3500.10"), TEXT("5200.10") },
		{ TEXT("16"), 16, 400, 5, TEXT("4200.10"), TEXT("5900.10") },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJQuestRegenRow* Row = Table->FindRow<FLXJQuestRegenRow>(
			FName(Anchor.RowName), TEXT("QuestRegenTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s Regentype"), *Tag), Row->Regentype, Anchor.Regentype);
		TestEqual(*FString::Printf(TEXT("%s Condition"), *Tag), Row->Condition, 1);
		TestEqual(*FString::Printf(TEXT("%s MonsterArg"), *Tag), Row->MonsterArg, 1);
		TestEqual(*FString::Printf(TEXT("%s MonsterId"), *Tag), Row->MonsterId, Anchor.MonsterId);
		TestEqual(*FString::Printf(TEXT("%s Radius"), *Tag), Row->Radius, Anchor.Radius);
		TestEqual(*FString::Printf(TEXT("%s OnePosX"), *Tag), Row->OnePosX, FString(Anchor.OnePosX));
		TestEqual(*FString::Printf(TEXT("%s OnePosY"), *Tag), Row->OnePosY, FString(Anchor.OnePosY));
		TestEqual(*FString::Printf(TEXT("%s PosType"), *Tag), Row->PosType, 0);
		TestEqual(*FString::Printf(TEXT("%s PosX"), *Tag), Row->PosX, FString(TEXT("12499.63")));
		TestEqual(*FString::Printf(TEXT("%s PosY"), *Tag), Row->PosY, FString(TEXT("5933.75")));
		TestEqual(*FString::Printf(TEXT("%s PosTail"), *Tag), Row->PosTail, 10);
	}

	int32 BadRowNames = 0;
	int32 BadConstants = 0;
	TSet<int32> Regentypes;
	TSet<int32> MonsterIds;
	TSet<FString> OnePosPairs;
	int32 RegentypeMin = MAX_int32;
	int32 RegentypeMax = 0;
	int32 Radius10Rows = 0;
	int32 Radius5Rows = 0;
	int32 FirstHalfBad = 0;
	int32 SecondHalfBad = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJQuestRegenRow* Row = Table->FindRow<FLXJQuestRegenRow>(Pair.Key,
			TEXT("QuestRegenTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->Regentype))
		{
			++BadRowNames;
		}
		if (Row->Condition != 1 || Row->MonsterArg != 1 || Row->PosType != 0
			|| Row->PosX != TEXT("12499.63") || Row->PosY != TEXT("5933.75")
			|| Row->PosTail != 10)
		{
			++BadConstants;
		}
		if (Row->Regentype <= 8 && Row->Radius != 10)
		{
			++FirstHalfBad;
		}
		if (Row->Regentype >= 9 && Row->Radius != 5)
		{
			++SecondHalfBad;
		}
		if (Row->Radius == 10)
		{
			++Radius10Rows;
		}
		if (Row->Radius == 5)
		{
			++Radius5Rows;
		}
		Regentypes.Add(Row->Regentype);
		MonsterIds.Add(Row->MonsterId);
		OnePosPairs.Add(Row->OnePosX + TEXT("|") + Row->OnePosY);
		RegentypeMin = FMath::Min(RegentypeMin, Row->Regentype);
		RegentypeMax = FMath::Max(RegentypeMax, Row->Regentype);
	}
	TestEqual(TEXT("row names equal the decimal Regentype on all 16 rows"), BadRowNames, 0);
	TestEqual(TEXT("Condition/MonsterArg/PosType/PosX/PosY/PosTail are constant on all rows"),
		BadConstants, 0);
	TestEqual(TEXT("Regentype has 16 distinct values"), Regentypes.Num(), 16);
	TestEqual(TEXT("Regentype minimum"), RegentypeMin, 1);
	TestEqual(TEXT("Regentype maximum"), RegentypeMax, 16);
	TestEqual(TEXT("MonsterId has 8 distinct values"), MonsterIds.Num(), 8);
	TestEqual(TEXT("OnePos pairs have 10 distinct values"), OnePosPairs.Num(), 10);
	TestEqual(TEXT("Radius is 10 on Regentype 1-8"), FirstHalfBad, 0);
	TestEqual(TEXT("Radius is 5 on Regentype 9-16"), SecondHalfBad, 0);
	TestEqual(TEXT("Radius 10 row count"), Radius10Rows, 8);
	TestEqual(TEXT("Radius 5 row count"), Radius5Rows, 8);

	// Cross reference: every MonsterId exists in DT_Monster (659 client MonsterList rows) and the
	// monster row's own MonsterId equals the referenced id.
	UDataTable* MonsterTable = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_Monster.DT_Monster"));
	if (TestNotNull(TEXT("monster table loads"), MonsterTable))
	{
		TestEqual(TEXT("DT_Monster has 659 client rows"), MonsterTable->GetRowMap().Num(), 659);
		int32 MissingRefs = 0;
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJQuestRegenRow* Row = Table->FindRow<FLXJQuestRegenRow>(Pair.Key,
				TEXT("QuestRegenTableTest"), false);
			if (!Row)
			{
				continue;
			}
			const FString MonsterRowName = FString::FromInt(Row->MonsterId);
			const FLXJMonsterRow* Monster = MonsterTable->FindRow<FLXJMonsterRow>(
				FName(*MonsterRowName), TEXT("QuestRegenTableTest"), false);
			if (!Monster || Monster->MonsterId != Row->MonsterId)
			{
				++MissingRefs;
			}
		}
		TestEqual(TEXT("all 16 MonsterId references resolve in DT_Monster"), MissingRefs, 0);
	}

	TestEqual(TEXT("Regentype 16 exists"), Table->FindRow<FLXJQuestRegenRow>(FName(TEXT("16")),
		TEXT("QuestRegenTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("Regentype 17 is not a row"), Table->FindRow<FLXJQuestRegenRow>(
		FName(TEXT("17")), TEXT("QuestRegenTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("Regentype 0 is not a row"), Table->FindRow<FLXJQuestRegenRow>(
		FName(TEXT("0")), TEXT("QuestRegenTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-630: the read-only reader returns the same contract, sorted by Regentype.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJQuestRegenReaderTest,
	"LingXuJie.QuestRegen.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJQuestRegenReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJQuestRegenDef>& All = LXJQuestRegens::All();
	if (!TestEqual(TEXT("reader returns all 16 client rows"), All.Num(), 16))
	{
		return false;
	}
	TestEqual(TEXT("first row Regentype"), All[0].Regentype, 1);
	TestEqual(TEXT("first row MonsterId"), All[0].MonsterId, 163);
	TestEqual(TEXT("first row Radius"), All[0].Radius, 10);
	TestEqual(TEXT("first row OnePosX"), All[0].OnePosX, FString(TEXT("2628.10")));
	TestEqual(TEXT("first row OnePosY"), All[0].OnePosY, FString(TEXT("2729.10")));
	TestEqual(TEXT("first row PosX"), All[0].PosX, FString(TEXT("12499.63")));
	TestEqual(TEXT("first row PosY"), All[0].PosY, FString(TEXT("5933.75")));
	TestEqual(TEXT("ninth row Regentype"), All[8].Regentype, 9);
	TestEqual(TEXT("ninth row MonsterId"), All[8].MonsterId, 399);
	TestEqual(TEXT("ninth row Radius"), All[8].Radius, 5);
	TestEqual(TEXT("ninth row OnePosX"), All[8].OnePosX, FString(TEXT("4600.10")));
	TestEqual(TEXT("ninth row OnePosY"), All[8].OnePosY, FString(TEXT("5300.10")));
	TestEqual(TEXT("last row Regentype"), All[15].Regentype, 16);
	TestEqual(TEXT("last row MonsterId"), All[15].MonsterId, 400);
	TestEqual(TEXT("last row Radius"), All[15].Radius, 5);
	TestEqual(TEXT("last row OnePosX"), All[15].OnePosX, FString(TEXT("4200.10")));
	TestEqual(TEXT("last row OnePosY"), All[15].OnePosY, FString(TEXT("5900.10")));

	int32 BadOrder = 0;
	int32 Unfindable = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		if (Index > 0 && All[Index - 1].Regentype >= All[Index].Regentype)
		{
			++BadOrder;
		}
		const FLXJQuestRegenDef* Found = LXJQuestRegens::FindByRegentype(All[Index].Regentype);
		if (!Found || Found->Regentype != All[Index].Regentype
			|| Found->MonsterId != All[Index].MonsterId || Found->Radius != All[Index].Radius
			|| Found->OnePosX != All[Index].OnePosX || Found->OnePosY != All[Index].OnePosY)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("catalog is sorted ascending by Regentype"), BadOrder, 0);
	TestEqual(TEXT("FindByRegentype finds every catalog row"), Unfindable, 0);

	const FLXJQuestRegenDef* Row2 = LXJQuestRegens::FindByRegentype(2);
	if (TestNotNull(TEXT("Regentype 2 exists"), Row2))
	{
		TestEqual(TEXT("row 2 MonsterId"), Row2->MonsterId, 162);
		TestEqual(TEXT("row 2 OnePosX"), Row2->OnePosX, FString(TEXT("10419.97")));
		TestEqual(TEXT("row 2 OnePosY"), Row2->OnePosY, FString(TEXT("2791.87")));
	}
	const FLXJQuestRegenDef* Row16 = LXJQuestRegens::FindByRegentype(16);
	if (TestNotNull(TEXT("Regentype 16 exists"), Row16))
	{
		TestEqual(TEXT("row 16 MonsterId"), Row16->MonsterId, 400);
		TestEqual(TEXT("row 16 Radius"), Row16->Radius, 5);
		TestEqual(TEXT("row 16 PosTail"), Row16->PosTail, 10);
	}
	TestNull(TEXT("Regentype 0 is not a row"), LXJQuestRegens::FindByRegentype(0));
	TestNull(TEXT("Regentype 17 is not a row"), LXJQuestRegens::FindByRegentype(17));
	TestNull(TEXT("Regentype -1 is not a row"), LXJQuestRegens::FindByRegentype(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
