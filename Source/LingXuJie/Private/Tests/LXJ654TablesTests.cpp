#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJEffectList.h"
#include "LXJEffectListTable.h"
#include "LXJKyungGongInfo.h"
#include "LXJKyungGongInfoTable.h"
#include "LXJItemRandomboxCeiling.h"
#include "LXJItemRandomboxCeilingTable.h"
#include "LXJItemDragonBlessingOptionInfo.h"
#include "LXJItemDragonBlessingOptionInfoTable.h"
#include "LXJMotionList.h"
#include "LXJMotionListTable.h"
#include "Engine/DataTable.h"

// LXJ-654: five authoritative tables -> five imported DataTables (130 / 5 / 5 / 4 / 2 source rows).
// Column names are literal candidate labels (header names for Item_DragonBlessingOptionInfo) and
// their runtime meaning is NOT interpreted.

// LXJ-654: EffectList.bin: 130 effect file names (UTF-8). Row name = decimal EntryIndex 0..129.
namespace
{
	struct Lxj654EffectListAnchor { const TCHAR* RowName; int32 EntryIndex; const TCHAR* EffectFile; };
	const Lxj654EffectListAnchor Lxj654EffectListAnchors[] = {
		{ TEXT("0"), 0, TEXT("become_h.chx") },
		{ TEXT("1"), 1, TEXT("become_k.chx") },
		{ TEXT("2"), 2, TEXT("eff_allfill.chx") },
		{ TEXT("63"), 63, TEXT("eff_ex_hitt_01.chx") },
		{ TEXT("64"), 64, TEXT("eff_ex_hitw_01.chx") },
		{ TEXT("126"), 126, TEXT("effc016_c.chx") },
		{ TEXT("127"), 127, TEXT("effc016_r.chx") },
		{ TEXT("128"), 128, TEXT("effc016_v.chx") },
		{ TEXT("129"), 129, TEXT("effc003.mod") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654EffectListTableTest,
	"LingXuJie.EffectList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654EffectListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_EffectList.DT_EffectList"));
	if (!TestNotNull(TEXT("EffectList table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 130 client EffectList rows are present"),
		Table->GetRowMap().Num(), 130);
	for (const Lxj654EffectListAnchor& Anchor : Lxj654EffectListAnchors)
	{
		const FLXJEffectListRow* Row = Table->FindRow<FLXJEffectListRow>(
			FName(Anchor.RowName), TEXT("LXJ654EffectListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryIndex"), Anchor.RowName),
			Row->EntryIndex, Anchor.EntryIndex);
		TestTrue(*FString::Printf(TEXT("row %s EffectFile verbatim"), Anchor.RowName),
			Row->EffectFile.Equals(FString(Anchor.EffectFile), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("row 130 is absent"), Table->FindRow<FLXJEffectListRow>(
		FName(TEXT("130")), TEXT("LXJ654EffectListTableTest"), false));
	TestNull(TEXT("row 131 is absent"), Table->FindRow<FLXJEffectListRow>(
		FName(TEXT("131")), TEXT("LXJ654EffectListTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654EffectListReaderTest,
	"LingXuJie.EffectList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654EffectListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJEffectListDef>& All = LXJEffectLists::All();
	if (!TestEqual(TEXT("reader returns all 130 client rows"), All.Num(), 130))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryIndex"),
			All[Index - 1].EntryIndex <= All[Index].EntryIndex);
	}
	for (const Lxj654EffectListAnchor& Anchor : Lxj654EffectListAnchors)
	{
		const FLXJEffectListDef* Found = LXJEffectLists::FindByEntryIndex(Anchor.EntryIndex);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) EntryIndex"), Anchor.RowName),
			Found->EntryIndex, Anchor.EntryIndex);
		TestTrue(*FString::Printf(TEXT("FindByEntryIndex(%s) EffectFile verbatim"), Anchor.RowName),
			Found->EffectFile.Equals(FString(Anchor.EffectFile), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("EntryIndex 130 is not a row"), LXJEffectLists::FindByEntryIndex(130));
	TestNull(TEXT("EntryIndex 131 is not a row"), LXJEffectLists::FindByEntryIndex(131));
	return true;
}

// LXJ-654: KyungGongInfo.bin: 5 rows x 9 tab columns (CP949). Row name = decimal EntryId 2600..2604.
namespace
{
	struct Lxj654KyungGongInfoAnchor { const TCHAR* RowName; int32 EntryId; const TCHAR* DisplayName; int32 Value2; int32 Value3; int32 Value4; int32 Value5; int32 Value6; int32 Value7; int32 Value8; };
	const Lxj654KyungGongInfoAnchor Lxj654KyungGongInfoAnchors[] = {
		{ TEXT("2600"), 2600, TEXT("신행백변"), 5, 1, 600, 2500, -1, 151, 152 },
		{ TEXT("2601"), 2601, TEXT("제운종"), 7, 1, 750, 2500, -1, 154, 155 },
		{ TEXT("2602"), 2602, TEXT("초상비"), 10, 2, 900, 2000, -1, 157, 158 },
		{ TEXT("2603"), 2603, TEXT("허공답보"), 13, 2, 1050, 1500, -1, 160, 161 },
		{ TEXT("2604"), 2604, TEXT("능공허도"), 15, 3, 1200, 1000, -1, 163, 164 },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654KyungGongInfoTableTest,
	"LingXuJie.KyungGongInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654KyungGongInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_KyungGongInfo.DT_KyungGongInfo"));
	if (!TestNotNull(TEXT("KyungGongInfo table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 5 client KyungGongInfo rows are present"),
		Table->GetRowMap().Num(), 5);
	for (const Lxj654KyungGongInfoAnchor& Anchor : Lxj654KyungGongInfoAnchors)
	{
		const FLXJKyungGongInfoRow* Row = Table->FindRow<FLXJKyungGongInfoRow>(
			FName(Anchor.RowName), TEXT("LXJ654KyungGongInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryId"), Anchor.RowName),
			Row->EntryId, Anchor.EntryId);
		TestTrue(*FString::Printf(TEXT("row %s DisplayName verbatim"), Anchor.RowName),
			Row->DisplayName.Equals(FString(Anchor.DisplayName), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("row %s Value2"), Anchor.RowName),
			Row->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("row %s Value3"), Anchor.RowName),
			Row->Value3, Anchor.Value3);
		TestEqual(*FString::Printf(TEXT("row %s Value4"), Anchor.RowName),
			Row->Value4, Anchor.Value4);
		TestEqual(*FString::Printf(TEXT("row %s Value5"), Anchor.RowName),
			Row->Value5, Anchor.Value5);
		TestEqual(*FString::Printf(TEXT("row %s Value6"), Anchor.RowName),
			Row->Value6, Anchor.Value6);
		TestEqual(*FString::Printf(TEXT("row %s Value7"), Anchor.RowName),
			Row->Value7, Anchor.Value7);
		TestEqual(*FString::Printf(TEXT("row %s Value8"), Anchor.RowName),
			Row->Value8, Anchor.Value8);
	}
	TestNull(TEXT("row 2599 is absent"), Table->FindRow<FLXJKyungGongInfoRow>(
		FName(TEXT("2599")), TEXT("LXJ654KyungGongInfoTableTest"), false));
	TestNull(TEXT("row 2605 is absent"), Table->FindRow<FLXJKyungGongInfoRow>(
		FName(TEXT("2605")), TEXT("LXJ654KyungGongInfoTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654KyungGongInfoReaderTest,
	"LingXuJie.KyungGongInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654KyungGongInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJKyungGongInfoDef>& All = LXJKyungGongInfos::All();
	if (!TestEqual(TEXT("reader returns all 5 client rows"), All.Num(), 5))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryId"),
			All[Index - 1].EntryId <= All[Index].EntryId);
	}
	for (const Lxj654KyungGongInfoAnchor& Anchor : Lxj654KyungGongInfoAnchors)
	{
		const FLXJKyungGongInfoDef* Found = LXJKyungGongInfos::FindByEntryId(Anchor.EntryId);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryId(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) EntryId"), Anchor.RowName),
			Found->EntryId, Anchor.EntryId);
		TestTrue(*FString::Printf(TEXT("FindByEntryId(%s) DisplayName verbatim"), Anchor.RowName),
			Found->DisplayName.Equals(FString(Anchor.DisplayName), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Value2"), Anchor.RowName),
			Found->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Value3"), Anchor.RowName),
			Found->Value3, Anchor.Value3);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Value4"), Anchor.RowName),
			Found->Value4, Anchor.Value4);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Value5"), Anchor.RowName),
			Found->Value5, Anchor.Value5);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Value6"), Anchor.RowName),
			Found->Value6, Anchor.Value6);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Value7"), Anchor.RowName),
			Found->Value7, Anchor.Value7);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Value8"), Anchor.RowName),
			Found->Value8, Anchor.Value8);
	}
	TestNull(TEXT("EntryId 2599 is not a row"), LXJKyungGongInfos::FindByEntryId(2599));
	TestNull(TEXT("EntryId 2605 is not a row"), LXJKyungGongInfos::FindByEntryId(2605));
	return true;
}

// LXJ-654: ItemRandomboxCeiling.bin: 5 data directive lines (UTF-8). Row name = symbolic directive name.
namespace
{
	struct Lxj654ItemRandomboxCeilingAnchor { const TCHAR* RowName; int32 LineNumber; const TCHAR* Directive; int32 Arg1; int32 Arg2; int32 Arg3; int32 Arg4; };
	const Lxj654ItemRandomboxCeilingAnchor Lxj654ItemRandomboxCeilingAnchors[] = {
		{ TEXT("RANDOMBOXIDX"), 2, TEXT("RANDOMBOXIDX"), 62196, -1, -1, -1 },
		{ TEXT("CEILING_01_MAXCOUNT"), 3, TEXT("CEILING_01_MAXCOUNT"), 190, -1, -1, -1 },
		{ TEXT("CEILINGITEM_01_1"), 4, TEXT("CEILINGITEM_01"), 62193, 1, 500000, 4 },
		{ TEXT("CEILINGITEM_01_2"), 5, TEXT("CEILINGITEM_01"), 62195, 1, 500000, 6 },
		{ TEXT("RANDOMBOXEND"), 6, TEXT("RANDOMBOXEND"), -1, -1, -1, -1 },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654ItemRandomboxCeilingTableTest,
	"LingXuJie.ItemRandomboxCeiling.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654ItemRandomboxCeilingTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_ItemRandomboxCeiling.DT_ItemRandomboxCeiling"));
	if (!TestNotNull(TEXT("ItemRandomboxCeiling table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 5 client ItemRandomboxCeiling rows are present"),
		Table->GetRowMap().Num(), 5);
	for (const Lxj654ItemRandomboxCeilingAnchor& Anchor : Lxj654ItemRandomboxCeilingAnchors)
	{
		const FLXJItemRandomboxCeilingRow* Row = Table->FindRow<FLXJItemRandomboxCeilingRow>(
			FName(Anchor.RowName), TEXT("LXJ654ItemRandomboxCeilingTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s LineNumber"), Anchor.RowName),
			Row->LineNumber, Anchor.LineNumber);
		TestTrue(*FString::Printf(TEXT("row %s Directive verbatim"), Anchor.RowName),
			Row->Directive.Equals(FString(Anchor.Directive), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("row %s Arg1"), Anchor.RowName),
			Row->Arg1, Anchor.Arg1);
		TestEqual(*FString::Printf(TEXT("row %s Arg2"), Anchor.RowName),
			Row->Arg2, Anchor.Arg2);
		TestEqual(*FString::Printf(TEXT("row %s Arg3"), Anchor.RowName),
			Row->Arg3, Anchor.Arg3);
		TestEqual(*FString::Printf(TEXT("row %s Arg4"), Anchor.RowName),
			Row->Arg4, Anchor.Arg4);
	}
	TestNull(TEXT("row 1 is absent"), Table->FindRow<FLXJItemRandomboxCeilingRow>(
		FName(TEXT("1")), TEXT("LXJ654ItemRandomboxCeilingTableTest"), false));
	TestNull(TEXT("row 7 is absent"), Table->FindRow<FLXJItemRandomboxCeilingRow>(
		FName(TEXT("7")), TEXT("LXJ654ItemRandomboxCeilingTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654ItemRandomboxCeilingReaderTest,
	"LingXuJie.ItemRandomboxCeiling.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654ItemRandomboxCeilingReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJItemRandomboxCeilingDef>& All = LXJItemRandomboxCeilings::All();
	if (!TestEqual(TEXT("reader returns all 5 client rows"), All.Num(), 5))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by LineNumber"),
			All[Index - 1].LineNumber <= All[Index].LineNumber);
	}
	for (const Lxj654ItemRandomboxCeilingAnchor& Anchor : Lxj654ItemRandomboxCeilingAnchors)
	{
		const FLXJItemRandomboxCeilingDef* Found = LXJItemRandomboxCeilings::FindByLineNumber(Anchor.LineNumber);
		if (!TestNotNull(*FString::Printf(TEXT("FindByLineNumber(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByLineNumber(%s) LineNumber"), Anchor.RowName),
			Found->LineNumber, Anchor.LineNumber);
		TestTrue(*FString::Printf(TEXT("FindByLineNumber(%s) Directive verbatim"), Anchor.RowName),
			Found->Directive.Equals(FString(Anchor.Directive), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("FindByLineNumber(%s) Arg1"), Anchor.RowName),
			Found->Arg1, Anchor.Arg1);
		TestEqual(*FString::Printf(TEXT("FindByLineNumber(%s) Arg2"), Anchor.RowName),
			Found->Arg2, Anchor.Arg2);
		TestEqual(*FString::Printf(TEXT("FindByLineNumber(%s) Arg3"), Anchor.RowName),
			Found->Arg3, Anchor.Arg3);
		TestEqual(*FString::Printf(TEXT("FindByLineNumber(%s) Arg4"), Anchor.RowName),
			Found->Arg4, Anchor.Arg4);
	}
	TestNull(TEXT("LineNumber 1 is not a row"), LXJItemRandomboxCeilings::FindByLineNumber(1));
	TestNull(TEXT("LineNumber 7 is not a row"), LXJItemRandomboxCeilings::FindByLineNumber(7));
	return true;
}

// LXJ-654: Item_DragonBlessingOptionInfo.bin: 4 rows x 33 tab tokens (CP949), header names preserved in schema. Row name = orb name without '#'.
namespace
{
	struct Lxj654ItemDragonBlessingOptionInfoAnchor { const TCHAR* RowName; const TCHAR* Kind; int32 Value1; int32 Value2; int32 Value3; int32 Value4; int32 Value5; int32 Value6; int32 Value7; int32 Value8; int32 Value9; int32 Value10; int32 Value11; int32 Value12; int32 Value13; int32 Value14; int32 Value15; int32 Value16; int32 Value17; int32 Value18; int32 Value19; int32 Value20; int32 Value21; int32 Value22; int32 Value23; int32 Value24; int32 Value25; int32 Value26; int32 Value27; int32 Value28; int32 Value29; int32 Value30; int32 Value31; int32 Value32; };
	const Lxj654ItemDragonBlessingOptionInfoAnchor Lxj654ItemDragonBlessingOptionInfoAnchors[] = {
		{ TEXT("BLUEORB"), TEXT("#BLUEORB"), 75, 75, 75, 75, 5, 20, 20, 70, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 },
		{ TEXT("REDORB"), TEXT("#REDORB"), 0, 0, 0, 0, 0, 0, 0, 0, 6, 6, 15, 60, 25, 10, 8, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 },
		{ TEXT("WHITEORB"), TEXT("#WHITEORB"), 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 8, 2000, 700, 2500, 5, 80, 12, 12, 0, 0, 0, 0, 0, 0, 0, 0 },
		{ TEXT("YELLOWORB"), TEXT("#YELLOWORB"), 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 45, 10, 50, 50, 5, 70, 22, 65 },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654ItemDragonBlessingOptionInfoTableTest,
	"LingXuJie.ItemDragonBlessingOptionInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654ItemDragonBlessingOptionInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_ItemDragonBlessingOptionInfo.DT_ItemDragonBlessingOptionInfo"));
	if (!TestNotNull(TEXT("Item_DragonBlessingOptionInfo table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 4 client Item_DragonBlessingOptionInfo rows are present"),
		Table->GetRowMap().Num(), 4);
	for (const Lxj654ItemDragonBlessingOptionInfoAnchor& Anchor : Lxj654ItemDragonBlessingOptionInfoAnchors)
	{
		const FLXJItemDragonBlessingOptionInfoRow* Row = Table->FindRow<FLXJItemDragonBlessingOptionInfoRow>(
			FName(Anchor.RowName), TEXT("LXJ654ItemDragonBlessingOptionInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("row %s Kind verbatim"), Anchor.RowName),
			Row->Kind.Equals(FString(Anchor.Kind), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("row %s Value1"), Anchor.RowName),
			Row->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("row %s Value2"), Anchor.RowName),
			Row->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("row %s Value3"), Anchor.RowName),
			Row->Value3, Anchor.Value3);
		TestEqual(*FString::Printf(TEXT("row %s Value4"), Anchor.RowName),
			Row->Value4, Anchor.Value4);
		TestEqual(*FString::Printf(TEXT("row %s Value5"), Anchor.RowName),
			Row->Value5, Anchor.Value5);
		TestEqual(*FString::Printf(TEXT("row %s Value6"), Anchor.RowName),
			Row->Value6, Anchor.Value6);
		TestEqual(*FString::Printf(TEXT("row %s Value7"), Anchor.RowName),
			Row->Value7, Anchor.Value7);
		TestEqual(*FString::Printf(TEXT("row %s Value8"), Anchor.RowName),
			Row->Value8, Anchor.Value8);
		TestEqual(*FString::Printf(TEXT("row %s Value9"), Anchor.RowName),
			Row->Value9, Anchor.Value9);
		TestEqual(*FString::Printf(TEXT("row %s Value10"), Anchor.RowName),
			Row->Value10, Anchor.Value10);
		TestEqual(*FString::Printf(TEXT("row %s Value11"), Anchor.RowName),
			Row->Value11, Anchor.Value11);
		TestEqual(*FString::Printf(TEXT("row %s Value12"), Anchor.RowName),
			Row->Value12, Anchor.Value12);
		TestEqual(*FString::Printf(TEXT("row %s Value13"), Anchor.RowName),
			Row->Value13, Anchor.Value13);
		TestEqual(*FString::Printf(TEXT("row %s Value14"), Anchor.RowName),
			Row->Value14, Anchor.Value14);
		TestEqual(*FString::Printf(TEXT("row %s Value15"), Anchor.RowName),
			Row->Value15, Anchor.Value15);
		TestEqual(*FString::Printf(TEXT("row %s Value16"), Anchor.RowName),
			Row->Value16, Anchor.Value16);
		TestEqual(*FString::Printf(TEXT("row %s Value17"), Anchor.RowName),
			Row->Value17, Anchor.Value17);
		TestEqual(*FString::Printf(TEXT("row %s Value18"), Anchor.RowName),
			Row->Value18, Anchor.Value18);
		TestEqual(*FString::Printf(TEXT("row %s Value19"), Anchor.RowName),
			Row->Value19, Anchor.Value19);
		TestEqual(*FString::Printf(TEXT("row %s Value20"), Anchor.RowName),
			Row->Value20, Anchor.Value20);
		TestEqual(*FString::Printf(TEXT("row %s Value21"), Anchor.RowName),
			Row->Value21, Anchor.Value21);
		TestEqual(*FString::Printf(TEXT("row %s Value22"), Anchor.RowName),
			Row->Value22, Anchor.Value22);
		TestEqual(*FString::Printf(TEXT("row %s Value23"), Anchor.RowName),
			Row->Value23, Anchor.Value23);
		TestEqual(*FString::Printf(TEXT("row %s Value24"), Anchor.RowName),
			Row->Value24, Anchor.Value24);
		TestEqual(*FString::Printf(TEXT("row %s Value25"), Anchor.RowName),
			Row->Value25, Anchor.Value25);
		TestEqual(*FString::Printf(TEXT("row %s Value26"), Anchor.RowName),
			Row->Value26, Anchor.Value26);
		TestEqual(*FString::Printf(TEXT("row %s Value27"), Anchor.RowName),
			Row->Value27, Anchor.Value27);
		TestEqual(*FString::Printf(TEXT("row %s Value28"), Anchor.RowName),
			Row->Value28, Anchor.Value28);
		TestEqual(*FString::Printf(TEXT("row %s Value29"), Anchor.RowName),
			Row->Value29, Anchor.Value29);
		TestEqual(*FString::Printf(TEXT("row %s Value30"), Anchor.RowName),
			Row->Value30, Anchor.Value30);
		TestEqual(*FString::Printf(TEXT("row %s Value31"), Anchor.RowName),
			Row->Value31, Anchor.Value31);
		TestEqual(*FString::Printf(TEXT("row %s Value32"), Anchor.RowName),
			Row->Value32, Anchor.Value32);
	}
	TestNull(TEXT("row GREENORB is absent"), Table->FindRow<FLXJItemDragonBlessingOptionInfoRow>(
		FName(TEXT("GREENORB")), TEXT("LXJ654ItemDragonBlessingOptionInfoTableTest"), false));
	TestNull(TEXT("row BLACKORB is absent"), Table->FindRow<FLXJItemDragonBlessingOptionInfoRow>(
		FName(TEXT("BLACKORB")), TEXT("LXJ654ItemDragonBlessingOptionInfoTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654ItemDragonBlessingOptionInfoReaderTest,
	"LingXuJie.ItemDragonBlessingOptionInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654ItemDragonBlessingOptionInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJItemDragonBlessingOptionInfoDef>& All = LXJItemDragonBlessingOptionInfos::All();
	if (!TestEqual(TEXT("reader returns all 4 client rows"), All.Num(), 4))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestFalse(TEXT("rows sort ascending by Kind"),
			(All[Index].Kind.Compare(All[Index - 1].Kind, ESearchCase::CaseSensitive) < 0));
	}
	for (const Lxj654ItemDragonBlessingOptionInfoAnchor& Anchor : Lxj654ItemDragonBlessingOptionInfoAnchors)
	{
		const FLXJItemDragonBlessingOptionInfoDef* Found = LXJItemDragonBlessingOptionInfos::FindByKind(Anchor.Kind);
		if (!TestNotNull(*FString::Printf(TEXT("FindByKind(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("FindByKind(%s) Kind verbatim"), Anchor.RowName),
			Found->Kind.Equals(FString(Anchor.Kind), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value1"), Anchor.RowName),
			Found->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value2"), Anchor.RowName),
			Found->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value3"), Anchor.RowName),
			Found->Value3, Anchor.Value3);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value4"), Anchor.RowName),
			Found->Value4, Anchor.Value4);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value5"), Anchor.RowName),
			Found->Value5, Anchor.Value5);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value6"), Anchor.RowName),
			Found->Value6, Anchor.Value6);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value7"), Anchor.RowName),
			Found->Value7, Anchor.Value7);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value8"), Anchor.RowName),
			Found->Value8, Anchor.Value8);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value9"), Anchor.RowName),
			Found->Value9, Anchor.Value9);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value10"), Anchor.RowName),
			Found->Value10, Anchor.Value10);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value11"), Anchor.RowName),
			Found->Value11, Anchor.Value11);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value12"), Anchor.RowName),
			Found->Value12, Anchor.Value12);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value13"), Anchor.RowName),
			Found->Value13, Anchor.Value13);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value14"), Anchor.RowName),
			Found->Value14, Anchor.Value14);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value15"), Anchor.RowName),
			Found->Value15, Anchor.Value15);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value16"), Anchor.RowName),
			Found->Value16, Anchor.Value16);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value17"), Anchor.RowName),
			Found->Value17, Anchor.Value17);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value18"), Anchor.RowName),
			Found->Value18, Anchor.Value18);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value19"), Anchor.RowName),
			Found->Value19, Anchor.Value19);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value20"), Anchor.RowName),
			Found->Value20, Anchor.Value20);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value21"), Anchor.RowName),
			Found->Value21, Anchor.Value21);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value22"), Anchor.RowName),
			Found->Value22, Anchor.Value22);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value23"), Anchor.RowName),
			Found->Value23, Anchor.Value23);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value24"), Anchor.RowName),
			Found->Value24, Anchor.Value24);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value25"), Anchor.RowName),
			Found->Value25, Anchor.Value25);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value26"), Anchor.RowName),
			Found->Value26, Anchor.Value26);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value27"), Anchor.RowName),
			Found->Value27, Anchor.Value27);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value28"), Anchor.RowName),
			Found->Value28, Anchor.Value28);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value29"), Anchor.RowName),
			Found->Value29, Anchor.Value29);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value30"), Anchor.RowName),
			Found->Value30, Anchor.Value30);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value31"), Anchor.RowName),
			Found->Value31, Anchor.Value31);
		TestEqual(*FString::Printf(TEXT("FindByKind(%s) Value32"), Anchor.RowName),
			Found->Value32, Anchor.Value32);
	}
	TestNull(TEXT("Kind #GREENORB is not a row"), LXJItemDragonBlessingOptionInfos::FindByKind(TEXT("#GREENORB")));
	TestNull(TEXT("Kind #BLACKORB is not a row"), LXJItemDragonBlessingOptionInfos::FindByKind(TEXT("#BLACKORB")));
	return true;
}

// LXJ-654: motionList.bin: 2 rows x 2 space-separated columns (UTF-8). Row name = decimal EntryIndex 0..1.
namespace
{
	struct Lxj654MotionListAnchor { const TCHAR* RowName; int32 EntryIndex; int32 LeadingValue; const TCHAR* FileName; };
	const Lxj654MotionListAnchor Lxj654MotionListAnchors[] = {
		{ TEXT("0"), 0, 1, TEXT("Client/default.bin") },
		{ TEXT("1"), 1, 2, TEXT("Client/shadowGhost.bin") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654MotionListTableTest,
	"LingXuJie.MotionList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654MotionListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_MotionList.DT_MotionList"));
	if (!TestNotNull(TEXT("MotionList table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 2 client MotionList rows are present"),
		Table->GetRowMap().Num(), 2);
	for (const Lxj654MotionListAnchor& Anchor : Lxj654MotionListAnchors)
	{
		const FLXJMotionListRow* Row = Table->FindRow<FLXJMotionListRow>(
			FName(Anchor.RowName), TEXT("LXJ654MotionListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryIndex"), Anchor.RowName),
			Row->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("row %s LeadingValue"), Anchor.RowName),
			Row->LeadingValue, Anchor.LeadingValue);
		TestTrue(*FString::Printf(TEXT("row %s FileName verbatim"), Anchor.RowName),
			Row->FileName.Equals(FString(Anchor.FileName), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("row 2 is absent"), Table->FindRow<FLXJMotionListRow>(
		FName(TEXT("2")), TEXT("LXJ654MotionListTableTest"), false));
	TestNull(TEXT("row 3 is absent"), Table->FindRow<FLXJMotionListRow>(
		FName(TEXT("3")), TEXT("LXJ654MotionListTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ654MotionListReaderTest,
	"LingXuJie.MotionList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ654MotionListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJMotionListDef>& All = LXJMotionLists::All();
	if (!TestEqual(TEXT("reader returns all 2 client rows"), All.Num(), 2))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryIndex"),
			All[Index - 1].EntryIndex <= All[Index].EntryIndex);
	}
	for (const Lxj654MotionListAnchor& Anchor : Lxj654MotionListAnchors)
	{
		const FLXJMotionListDef* Found = LXJMotionLists::FindByEntryIndex(Anchor.EntryIndex);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) EntryIndex"), Anchor.RowName),
			Found->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) LeadingValue"), Anchor.RowName),
			Found->LeadingValue, Anchor.LeadingValue);
		TestTrue(*FString::Printf(TEXT("FindByEntryIndex(%s) FileName verbatim"), Anchor.RowName),
			Found->FileName.Equals(FString(Anchor.FileName), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("EntryIndex 2 is not a row"), LXJMotionLists::FindByEntryIndex(2));
	TestNull(TEXT("EntryIndex 3 is not a row"), LXJMotionLists::FindByEntryIndex(3));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
