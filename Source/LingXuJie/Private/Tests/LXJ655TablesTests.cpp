#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJSFList.h"
#include "LXJSFListTable.h"
#include "LXJTCImgList.h"
#include "LXJTCImgListTable.h"
#include "LXJDefaultMotion.h"
#include "LXJDefaultMotionTable.h"
#include "LXJShadowGhostMotion.h"
#include "LXJShadowGhostMotionTable.h"
#include "Engine/DataTable.h"

// LXJ-655: four authoritative tables -> four imported DataTables (1338 / 254 / 6 / 6 entries).
// SFList has three numeric columns; TCImgList has a declared count + up to 25 ids + 3 values;
// default.bin and shadowGhost.bin are CHT motion-group files (6 groups each). Column names are
// literal candidate labels and their runtime meaning is NOT interpreted.

// LXJ-655: SFList.bin: 1338 rows x 3 tab columns (UTF-8). Row name = decimal 0-based EntryIndex 0..1337.
namespace
{
	struct Lxj655SFListAnchor { const TCHAR* RowName; int32 EntryIndex; int32 Value1; int32 Value2; int32 Value3; };
	const Lxj655SFListAnchor Lxj655SFListAnchors[] = {
		{ TEXT("0"), 0, 1, 1, 11000 },
		{ TEXT("1"), 1, 1, 1, 11010 },
		{ TEXT("2"), 2, 1, 1, 11020 },
		{ TEXT("9"), 9, 1, 1, 11090 },
		{ TEXT("100"), 100, 1, 5, 19120 },
		{ TEXT("500"), 500, 3, 4, 29010 },
		{ TEXT("639"), 639, 5, 11, 50400 },
		{ TEXT("656"), 656, 5, 11, 50400 },
		{ TEXT("886"), 886, 6, 1, 36001 },
		{ TEXT("887"), 887, 6, 1, 36002 },
		{ TEXT("901"), 901, 6, 1, 36001 },
		{ TEXT("902"), 902, 6, 1, 36002 },
		{ TEXT("1335"), 1335, 8, 3, 8505 },
		{ TEXT("1336"), 1336, 8, 3, 8506 },
		{ TEXT("1337"), 1337, 7, 2, 55389 },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ655SFListTableTest,
	"LingXuJie.SFList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ655SFListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_SFList.DT_SFList"));
	if (!TestNotNull(TEXT("SFList table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 1338 client SFList rows are present"),
		Table->GetRowMap().Num(), 1338);
	for (const Lxj655SFListAnchor& Anchor : Lxj655SFListAnchors)
	{
		const FLXJSFListRow* Row = Table->FindRow<FLXJSFListRow>(
			FName(Anchor.RowName), TEXT("LXJ655SFListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryIndex"), Anchor.RowName),
			Row->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("row %s Value1"), Anchor.RowName),
			Row->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("row %s Value2"), Anchor.RowName),
			Row->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("row %s Value3"), Anchor.RowName),
			Row->Value3, Anchor.Value3);
	}
	TestNull(TEXT("row -1 is absent"), Table->FindRow<FLXJSFListRow>(
		FName(TEXT("-1")), TEXT("LXJ655SFListTableTest"), false));
	TestNull(TEXT("row 1338 is absent"), Table->FindRow<FLXJSFListRow>(
		FName(TEXT("1338")), TEXT("LXJ655SFListTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ655SFListReaderTest,
	"LingXuJie.SFList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ655SFListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJSFListDef>& All = LXJSFLists::All();
	if (!TestEqual(TEXT("reader returns all 1338 client rows"), All.Num(), 1338))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryIndex"),
			All[Index - 1].EntryIndex <= All[Index].EntryIndex);
	}
	for (const Lxj655SFListAnchor& Anchor : Lxj655SFListAnchors)
	{
		const FLXJSFListDef* Found = LXJSFLists::FindByEntryIndex(Anchor.EntryIndex);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) EntryIndex"), Anchor.RowName),
			Found->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value1"), Anchor.RowName),
			Found->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value2"), Anchor.RowName),
			Found->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value3"), Anchor.RowName),
			Found->Value3, Anchor.Value3);
	}
	TestNull(TEXT("EntryIndex -1 is not a row"), LXJSFLists::FindByEntryIndex(-1));
	TestNull(TEXT("EntryIndex 1338 is not a row"), LXJSFLists::FindByEntryIndex(1338));
	return true;
}

// LXJ-655: TCImgList.bin: 254 rows x 30 tab tokens (UTF-8). Row name = decimal EntryIndex 1..254; IdCount ids followed by 3 values, empty slots 0.
namespace
{
	struct Lxj655TCImgListAnchor { const TCHAR* RowName; int32 EntryIndex; int32 IdCount; int32 Id1; int32 Id2; int32 Id3; int32 Id4; int32 Id5; int32 Id6; int32 Id7; int32 Id8; int32 Id9; int32 Id10; int32 Id11; int32 Id12; int32 Id13; int32 Id14; int32 Id15; int32 Id16; int32 Id17; int32 Id18; int32 Id19; int32 Id20; int32 Id21; int32 Id22; int32 Id23; int32 Id24; int32 Id25; int32 Value1; int32 Value2; int32 Value3; };
	const Lxj655TCImgListAnchor Lxj655TCImgListAnchors[] = {
		{ TEXT("1"), 1, 1, 205, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 155, 35, 0 },
		{ TEXT("2"), 2, 1, 206, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 155, 35, 0 },
		{ TEXT("15"), 15, 1, 264, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 155, 70, 0 },
		{ TEXT("252"), 252, 10, 3342, 3343, 3344, 3345, 3346, 3347, 3348, 3349, 3350, 3351, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 155, 70, 15 },
		{ TEXT("254"), 254, 1, 3353, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 155, 70, 0 },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ655TCImgListTableTest,
	"LingXuJie.TCImgList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ655TCImgListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_TCImgList.DT_TCImgList"));
	if (!TestNotNull(TEXT("TCImgList table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 254 client TCImgList rows are present"),
		Table->GetRowMap().Num(), 254);
	for (const Lxj655TCImgListAnchor& Anchor : Lxj655TCImgListAnchors)
	{
		const FLXJTCImgListRow* Row = Table->FindRow<FLXJTCImgListRow>(
			FName(Anchor.RowName), TEXT("LXJ655TCImgListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryIndex"), Anchor.RowName),
			Row->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("row %s IdCount"), Anchor.RowName),
			Row->IdCount, Anchor.IdCount);
		TestEqual(*FString::Printf(TEXT("row %s Id1"), Anchor.RowName),
			Row->Id1, Anchor.Id1);
		TestEqual(*FString::Printf(TEXT("row %s Id2"), Anchor.RowName),
			Row->Id2, Anchor.Id2);
		TestEqual(*FString::Printf(TEXT("row %s Id3"), Anchor.RowName),
			Row->Id3, Anchor.Id3);
		TestEqual(*FString::Printf(TEXT("row %s Id4"), Anchor.RowName),
			Row->Id4, Anchor.Id4);
		TestEqual(*FString::Printf(TEXT("row %s Id5"), Anchor.RowName),
			Row->Id5, Anchor.Id5);
		TestEqual(*FString::Printf(TEXT("row %s Id6"), Anchor.RowName),
			Row->Id6, Anchor.Id6);
		TestEqual(*FString::Printf(TEXT("row %s Id7"), Anchor.RowName),
			Row->Id7, Anchor.Id7);
		TestEqual(*FString::Printf(TEXT("row %s Id8"), Anchor.RowName),
			Row->Id8, Anchor.Id8);
		TestEqual(*FString::Printf(TEXT("row %s Id9"), Anchor.RowName),
			Row->Id9, Anchor.Id9);
		TestEqual(*FString::Printf(TEXT("row %s Id10"), Anchor.RowName),
			Row->Id10, Anchor.Id10);
		TestEqual(*FString::Printf(TEXT("row %s Id11"), Anchor.RowName),
			Row->Id11, Anchor.Id11);
		TestEqual(*FString::Printf(TEXT("row %s Id12"), Anchor.RowName),
			Row->Id12, Anchor.Id12);
		TestEqual(*FString::Printf(TEXT("row %s Id13"), Anchor.RowName),
			Row->Id13, Anchor.Id13);
		TestEqual(*FString::Printf(TEXT("row %s Id14"), Anchor.RowName),
			Row->Id14, Anchor.Id14);
		TestEqual(*FString::Printf(TEXT("row %s Id15"), Anchor.RowName),
			Row->Id15, Anchor.Id15);
		TestEqual(*FString::Printf(TEXT("row %s Id16"), Anchor.RowName),
			Row->Id16, Anchor.Id16);
		TestEqual(*FString::Printf(TEXT("row %s Id17"), Anchor.RowName),
			Row->Id17, Anchor.Id17);
		TestEqual(*FString::Printf(TEXT("row %s Id18"), Anchor.RowName),
			Row->Id18, Anchor.Id18);
		TestEqual(*FString::Printf(TEXT("row %s Id19"), Anchor.RowName),
			Row->Id19, Anchor.Id19);
		TestEqual(*FString::Printf(TEXT("row %s Id20"), Anchor.RowName),
			Row->Id20, Anchor.Id20);
		TestEqual(*FString::Printf(TEXT("row %s Id21"), Anchor.RowName),
			Row->Id21, Anchor.Id21);
		TestEqual(*FString::Printf(TEXT("row %s Id22"), Anchor.RowName),
			Row->Id22, Anchor.Id22);
		TestEqual(*FString::Printf(TEXT("row %s Id23"), Anchor.RowName),
			Row->Id23, Anchor.Id23);
		TestEqual(*FString::Printf(TEXT("row %s Id24"), Anchor.RowName),
			Row->Id24, Anchor.Id24);
		TestEqual(*FString::Printf(TEXT("row %s Id25"), Anchor.RowName),
			Row->Id25, Anchor.Id25);
		TestEqual(*FString::Printf(TEXT("row %s Value1"), Anchor.RowName),
			Row->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("row %s Value2"), Anchor.RowName),
			Row->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("row %s Value3"), Anchor.RowName),
			Row->Value3, Anchor.Value3);
	}
	TestNull(TEXT("row 0 is absent"), Table->FindRow<FLXJTCImgListRow>(
		FName(TEXT("0")), TEXT("LXJ655TCImgListTableTest"), false));
	TestNull(TEXT("row 255 is absent"), Table->FindRow<FLXJTCImgListRow>(
		FName(TEXT("255")), TEXT("LXJ655TCImgListTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ655TCImgListReaderTest,
	"LingXuJie.TCImgList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ655TCImgListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJTCImgListDef>& All = LXJTCImgLists::All();
	if (!TestEqual(TEXT("reader returns all 254 client rows"), All.Num(), 254))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryIndex"),
			All[Index - 1].EntryIndex <= All[Index].EntryIndex);
	}
	for (const Lxj655TCImgListAnchor& Anchor : Lxj655TCImgListAnchors)
	{
		const FLXJTCImgListDef* Found = LXJTCImgLists::FindByEntryIndex(Anchor.EntryIndex);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) EntryIndex"), Anchor.RowName),
			Found->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) IdCount"), Anchor.RowName),
			Found->IdCount, Anchor.IdCount);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id1"), Anchor.RowName),
			Found->Id1, Anchor.Id1);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id2"), Anchor.RowName),
			Found->Id2, Anchor.Id2);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id3"), Anchor.RowName),
			Found->Id3, Anchor.Id3);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id4"), Anchor.RowName),
			Found->Id4, Anchor.Id4);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id5"), Anchor.RowName),
			Found->Id5, Anchor.Id5);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id6"), Anchor.RowName),
			Found->Id6, Anchor.Id6);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id7"), Anchor.RowName),
			Found->Id7, Anchor.Id7);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id8"), Anchor.RowName),
			Found->Id8, Anchor.Id8);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id9"), Anchor.RowName),
			Found->Id9, Anchor.Id9);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id10"), Anchor.RowName),
			Found->Id10, Anchor.Id10);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id11"), Anchor.RowName),
			Found->Id11, Anchor.Id11);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id12"), Anchor.RowName),
			Found->Id12, Anchor.Id12);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id13"), Anchor.RowName),
			Found->Id13, Anchor.Id13);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id14"), Anchor.RowName),
			Found->Id14, Anchor.Id14);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id15"), Anchor.RowName),
			Found->Id15, Anchor.Id15);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id16"), Anchor.RowName),
			Found->Id16, Anchor.Id16);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id17"), Anchor.RowName),
			Found->Id17, Anchor.Id17);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id18"), Anchor.RowName),
			Found->Id18, Anchor.Id18);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id19"), Anchor.RowName),
			Found->Id19, Anchor.Id19);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id20"), Anchor.RowName),
			Found->Id20, Anchor.Id20);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id21"), Anchor.RowName),
			Found->Id21, Anchor.Id21);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id22"), Anchor.RowName),
			Found->Id22, Anchor.Id22);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id23"), Anchor.RowName),
			Found->Id23, Anchor.Id23);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id24"), Anchor.RowName),
			Found->Id24, Anchor.Id24);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Id25"), Anchor.RowName),
			Found->Id25, Anchor.Id25);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value1"), Anchor.RowName),
			Found->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value2"), Anchor.RowName),
			Found->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value3"), Anchor.RowName),
			Found->Value3, Anchor.Value3);
	}
	TestNull(TEXT("EntryIndex 0 is not a row"), LXJTCImgLists::FindByEntryIndex(0));
	TestNull(TEXT("EntryIndex 255 is not a row"), LXJTCImgLists::FindByEntryIndex(255));
	return true;
}

// LXJ-655: default.bin: 6 CHT groups (UTF-8), MotionId 0. Row name = group name (STAND/WALK/ATTACK/DIE/DAMAGE/RUN).
namespace
{
	struct Lxj655DefaultMotionAnchor { const TCHAR* RowName; const TCHAR* Group; int32 MotionId; int32 GroupIndex; int32 GroupCount; int32 MotionCount; const TCHAR* MotionIds; };
	const Lxj655DefaultMotionAnchor Lxj655DefaultMotionAnchors[] = {
		{ TEXT("STAND"), TEXT("STAND"), 0, 0, 1, 1, TEXT("1") },
		{ TEXT("WALK"), TEXT("WALK"), 0, 1, 1, 1, TEXT("2") },
		{ TEXT("ATTACK"), TEXT("ATTACK"), 0, 2, 2, 2, TEXT("3 4") },
		{ TEXT("DIE"), TEXT("DIE"), 0, 3, 4, 4, TEXT("8 9 10 11") },
		{ TEXT("DAMAGE"), TEXT("DAMAGE"), 0, 4, 3, 3, TEXT("5 6 7") },
		{ TEXT("RUN"), TEXT("RUN"), 0, 5, 1, 1, TEXT("12") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ655DefaultMotionTableTest,
	"LingXuJie.DefaultMotion.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ655DefaultMotionTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_DefaultMotion.DT_DefaultMotion"));
	if (!TestNotNull(TEXT("DefaultMotion table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 6 client DefaultMotion rows are present"),
		Table->GetRowMap().Num(), 6);
	for (const Lxj655DefaultMotionAnchor& Anchor : Lxj655DefaultMotionAnchors)
	{
		const FLXJDefaultMotionRow* Row = Table->FindRow<FLXJDefaultMotionRow>(
			FName(Anchor.RowName), TEXT("LXJ655DefaultMotionTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("row %s Group verbatim"), Anchor.RowName),
			Row->Group.Equals(FString(Anchor.Group), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("row %s MotionId"), Anchor.RowName),
			Row->MotionId, Anchor.MotionId);
		TestEqual(*FString::Printf(TEXT("row %s GroupIndex"), Anchor.RowName),
			Row->GroupIndex, Anchor.GroupIndex);
		TestEqual(*FString::Printf(TEXT("row %s GroupCount"), Anchor.RowName),
			Row->GroupCount, Anchor.GroupCount);
		TestEqual(*FString::Printf(TEXT("row %s MotionCount"), Anchor.RowName),
			Row->MotionCount, Anchor.MotionCount);
		TestTrue(*FString::Printf(TEXT("row %s MotionIds verbatim"), Anchor.RowName),
			Row->MotionIds.Equals(FString(Anchor.MotionIds), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("row __MISSING__ is absent"), Table->FindRow<FLXJDefaultMotionRow>(
		FName(TEXT("__MISSING__")), TEXT("LXJ655DefaultMotionTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ655DefaultMotionReaderTest,
	"LingXuJie.DefaultMotion.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ655DefaultMotionReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJDefaultMotionDef>& All = LXJDefaultMotions::All();
	if (!TestEqual(TEXT("reader returns all 6 client rows"), All.Num(), 6))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestFalse(TEXT("rows sort ascending by Group"),
			(All[Index].Group.Compare(All[Index - 1].Group, ESearchCase::CaseSensitive) < 0));
	}
	for (const Lxj655DefaultMotionAnchor& Anchor : Lxj655DefaultMotionAnchors)
	{
		const FLXJDefaultMotionDef* Found = LXJDefaultMotions::FindByGroup(Anchor.Group);
		if (!TestNotNull(*FString::Printf(TEXT("FindByGroup(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("FindByGroup(%s) Group verbatim"), Anchor.RowName),
			Found->Group.Equals(FString(Anchor.Group), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("FindByGroup(%s) MotionId"), Anchor.RowName),
			Found->MotionId, Anchor.MotionId);
		TestEqual(*FString::Printf(TEXT("FindByGroup(%s) GroupIndex"), Anchor.RowName),
			Found->GroupIndex, Anchor.GroupIndex);
		TestEqual(*FString::Printf(TEXT("FindByGroup(%s) GroupCount"), Anchor.RowName),
			Found->GroupCount, Anchor.GroupCount);
		TestEqual(*FString::Printf(TEXT("FindByGroup(%s) MotionCount"), Anchor.RowName),
			Found->MotionCount, Anchor.MotionCount);
		TestTrue(*FString::Printf(TEXT("FindByGroup(%s) MotionIds verbatim"), Anchor.RowName),
			Found->MotionIds.Equals(FString(Anchor.MotionIds), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("Group __missing__ is not a row"), LXJDefaultMotions::FindByGroup(TEXT("__missing__")));
	return true;
}

// LXJ-655: shadowGhost.bin: 6 CHT groups (UTF-8), MotionId 1. Row name = group name (STAND/WALK/ATTACK/DIE/DAMAGE/RUN); duplicate motion ids kept.
namespace
{
	struct Lxj655ShadowGhostMotionAnchor { const TCHAR* RowName; const TCHAR* Group; int32 MotionId; int32 GroupIndex; int32 GroupCount; int32 MotionCount; const TCHAR* MotionIds; };
	const Lxj655ShadowGhostMotionAnchor Lxj655ShadowGhostMotionAnchors[] = {
		{ TEXT("STAND"), TEXT("STAND"), 1, 0, 2, 2, TEXT("3 4") },
		{ TEXT("WALK"), TEXT("WALK"), 1, 1, 2, 2, TEXT("1 2") },
		{ TEXT("ATTACK"), TEXT("ATTACK"), 1, 2, 9, 9, TEXT("6 7 8 9 10 11 12 13 16") },
		{ TEXT("DIE"), TEXT("DIE"), 1, 3, 4, 4, TEXT("14 15 14 15") },
		{ TEXT("DAMAGE"), TEXT("DAMAGE"), 1, 4, 3, 3, TEXT("5 5 5") },
		{ TEXT("RUN"), TEXT("RUN"), 1, 5, 2, 2, TEXT("1 2") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ655ShadowGhostMotionTableTest,
	"LingXuJie.ShadowGhostMotion.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ655ShadowGhostMotionTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_ShadowGhostMotion.DT_ShadowGhostMotion"));
	if (!TestNotNull(TEXT("ShadowGhostMotion table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 6 client ShadowGhostMotion rows are present"),
		Table->GetRowMap().Num(), 6);
	for (const Lxj655ShadowGhostMotionAnchor& Anchor : Lxj655ShadowGhostMotionAnchors)
	{
		const FLXJShadowGhostMotionRow* Row = Table->FindRow<FLXJShadowGhostMotionRow>(
			FName(Anchor.RowName), TEXT("LXJ655ShadowGhostMotionTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("row %s Group verbatim"), Anchor.RowName),
			Row->Group.Equals(FString(Anchor.Group), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("row %s MotionId"), Anchor.RowName),
			Row->MotionId, Anchor.MotionId);
		TestEqual(*FString::Printf(TEXT("row %s GroupIndex"), Anchor.RowName),
			Row->GroupIndex, Anchor.GroupIndex);
		TestEqual(*FString::Printf(TEXT("row %s GroupCount"), Anchor.RowName),
			Row->GroupCount, Anchor.GroupCount);
		TestEqual(*FString::Printf(TEXT("row %s MotionCount"), Anchor.RowName),
			Row->MotionCount, Anchor.MotionCount);
		TestTrue(*FString::Printf(TEXT("row %s MotionIds verbatim"), Anchor.RowName),
			Row->MotionIds.Equals(FString(Anchor.MotionIds), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("row __MISSING__ is absent"), Table->FindRow<FLXJShadowGhostMotionRow>(
		FName(TEXT("__MISSING__")), TEXT("LXJ655ShadowGhostMotionTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ655ShadowGhostMotionReaderTest,
	"LingXuJie.ShadowGhostMotion.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ655ShadowGhostMotionReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJShadowGhostMotionDef>& All = LXJShadowGhostMotions::All();
	if (!TestEqual(TEXT("reader returns all 6 client rows"), All.Num(), 6))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestFalse(TEXT("rows sort ascending by Group"),
			(All[Index].Group.Compare(All[Index - 1].Group, ESearchCase::CaseSensitive) < 0));
	}
	for (const Lxj655ShadowGhostMotionAnchor& Anchor : Lxj655ShadowGhostMotionAnchors)
	{
		const FLXJShadowGhostMotionDef* Found = LXJShadowGhostMotions::FindByGroup(Anchor.Group);
		if (!TestNotNull(*FString::Printf(TEXT("FindByGroup(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("FindByGroup(%s) Group verbatim"), Anchor.RowName),
			Found->Group.Equals(FString(Anchor.Group), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("FindByGroup(%s) MotionId"), Anchor.RowName),
			Found->MotionId, Anchor.MotionId);
		TestEqual(*FString::Printf(TEXT("FindByGroup(%s) GroupIndex"), Anchor.RowName),
			Found->GroupIndex, Anchor.GroupIndex);
		TestEqual(*FString::Printf(TEXT("FindByGroup(%s) GroupCount"), Anchor.RowName),
			Found->GroupCount, Anchor.GroupCount);
		TestEqual(*FString::Printf(TEXT("FindByGroup(%s) MotionCount"), Anchor.RowName),
			Found->MotionCount, Anchor.MotionCount);
		TestTrue(*FString::Printf(TEXT("FindByGroup(%s) MotionIds verbatim"), Anchor.RowName),
			Found->MotionIds.Equals(FString(Anchor.MotionIds), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("Group __missing__ is not a row"), LXJShadowGhostMotions::FindByGroup(TEXT("__missing__")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
