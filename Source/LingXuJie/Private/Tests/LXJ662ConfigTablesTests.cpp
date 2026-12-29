#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJGameDesc.h"
#include "LXJGameDescTable.h"
#include "LXJServerList.h"
#include "LXJServerListTable.h"
#include "LXJLightCfg.h"
#include "LXJLightCfgTable.h"
#include "Engine/DataTable.h"

// LXJ-662: three authoritative config tables -> three imported DataTables
// (GameDesc 16 / ServerList 3 / LightCfg 16 rows).
// Values and column semantics come from the decompiled reference client; no prototype
// gameplay reads these tables.

// LXJ-662: GameDesc: 16 '*NAME value' directives. Row name = directive name without '*'.
namespace
{
	struct Lxj662GameDescAnchor { const TCHAR* RowName; const TCHAR* Directive; const TCHAR* ValueType; const TCHAR* TextValue; int32 IntValue; float FloatValue; float FloatValue2; };
	const Lxj662GameDescAnchor Lxj662GameDescAnchors[] = {
		{ TEXT("CAMERAANGLEX"), TEXT("*CAMERAANGLEX"), TEXT("float2"), TEXT(""), 0, -35.0f, 80.0f },
		{ TEXT("CAMERADISTANCE"), TEXT("*CAMERADISTANCE"), TEXT("float2"), TEXT(""), 0, 350.0f, 3300.0f },
		{ TEXT("DISPWIDTH"), TEXT("*DISPWIDTH"), TEXT("dword"), TEXT(""), 1024, 0.0f, 0.0f },
		{ TEXT("GRAVITY"), TEXT("*GRAVITY"), TEXT("float"), TEXT(""), 0, 1.0f, 0.0f },
		{ TEXT("MASTERVOLUME"), TEXT("*MASTERVOLUME"), TEXT("float"), TEXT(""), 0, 1.0f, 0.0f },
		{ TEXT("WINDOWTITLE"), TEXT("*WINDOWTITLE"), TEXT("string"), TEXT("新墨香"), 0, 0.0f, 0.0f },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ662GameDescTableTest,
	"LingXuJie.GameDesc.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ662GameDescTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_GameDesc.DT_GameDesc"));
	if (!TestNotNull(TEXT("GameDesc table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 16 client GameDesc directives are present"),
		Table->GetRowMap().Num(), 16);
	for (const Lxj662GameDescAnchor& Anchor : Lxj662GameDescAnchors)
	{
		const FLXJGameDescRow* Row = Table->FindRow<FLXJGameDescRow>(
			FName(Anchor.RowName), TEXT("LXJ662GameDescTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s Directive"), Anchor.RowName),
			Row->Directive, FString(Anchor.Directive));
		TestEqual(*FString::Printf(TEXT("row %s ValueType"), Anchor.RowName),
			Row->ValueType, FString(Anchor.ValueType));
		TestEqual(*FString::Printf(TEXT("row %s TextValue"), Anchor.RowName),
			Row->TextValue, FString(Anchor.TextValue));
		TestEqual(*FString::Printf(TEXT("row %s IntValue"), Anchor.RowName),
			Row->IntValue, Anchor.IntValue);
		TestEqual(*FString::Printf(TEXT("row %s FloatValue"), Anchor.RowName),
			Row->FloatValue, Anchor.FloatValue, 0.0001f);
		TestEqual(*FString::Printf(TEXT("row %s FloatValue2"), Anchor.RowName),
			Row->FloatValue2, Anchor.FloatValue2, 0.0001f);
	}
	TestNull(TEXT("row LIMITID is absent"), Table->FindRow<FLXJGameDescRow>(
		FName(TEXT("LIMITID")), TEXT("LXJ662GameDescTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ662GameDescReaderTest,
	"LingXuJie.GameDesc.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ662GameDescReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJGameDescDef>& All = LXJGameDescs::All();
	if (!TestEqual(TEXT("reader returns all 16 client rows"), All.Num(), 16))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by Name"),
			All[Index - 1].Name.Compare(All[Index].Name, ESearchCase::CaseSensitive) < 0);
	}
	for (const Lxj662GameDescAnchor& Anchor : Lxj662GameDescAnchors)
	{
		const FLXJGameDescDef* Found = LXJGameDescs::FindByName(Anchor.RowName);
		if (!TestNotNull(*FString::Printf(TEXT("FindByName(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByName(%s) Directive"), Anchor.RowName),
			Found->Directive, FString(Anchor.Directive));
		TestEqual(*FString::Printf(TEXT("FindByName(%s) ValueType"), Anchor.RowName),
			Found->ValueType, FString(Anchor.ValueType));
		TestEqual(*FString::Printf(TEXT("FindByName(%s) TextValue"), Anchor.RowName),
			Found->TextValue, FString(Anchor.TextValue));
		TestEqual(*FString::Printf(TEXT("FindByName(%s) IntValue"), Anchor.RowName),
			Found->IntValue, Anchor.IntValue);
		TestEqual(*FString::Printf(TEXT("FindByName(%s) FloatValue"), Anchor.RowName),
			Found->FloatValue, Anchor.FloatValue, 0.0001f);
		TestEqual(*FString::Printf(TEXT("FindByName(%s) FloatValue2"), Anchor.RowName),
			Found->FloatValue2, Anchor.FloatValue2, 0.0001f);
	}
	TestNull(TEXT("LIMITID is not a row"), LXJGameDescs::FindByName(TEXT("LIMITID")));
	TestNull(TEXT("dispwidth (wrong case) is not a row"), LXJGameDescs::FindByName(TEXT("dispwidth")));
	return true;
}

// LXJ-662: ServerList: 3 '*USERSERVER' lines. Row name = decimal ServerNo (4, 1, 3).
namespace
{
	struct Lxj662ServerListAnchor { const TCHAR* RowName; int32 EntryIndex; int32 ServerNo; int32 Enter; const TCHAR* DistributeIP; int32 DistributePort; const TCHAR* ServerName; };
	const Lxj662ServerListAnchor Lxj662ServerListAnchors[] = {
		{ TEXT("4"), 0, 4, 1, TEXT("118.184.169.78"), 14400, TEXT("金戈铁马（新服）") },
		{ TEXT("1"), 1, 1, 1, TEXT("118.184.169.82"), 14400, TEXT("群雄逐鹿") },
		{ TEXT("3"), 2, 3, 1, TEXT("118.184.169.77"), 14400, TEXT("破釜沉舟") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ662ServerListTableTest,
	"LingXuJie.ServerList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ662ServerListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_ServerList.DT_ServerList"));
	if (!TestNotNull(TEXT("ServerList table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 3 client ServerList rows are present"),
		Table->GetRowMap().Num(), 3);
	for (const Lxj662ServerListAnchor& Anchor : Lxj662ServerListAnchors)
	{
		const FLXJServerListRow* Row = Table->FindRow<FLXJServerListRow>(
			FName(Anchor.RowName), TEXT("LXJ662ServerListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryIndex"), Anchor.RowName),
			Row->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("row %s ServerNo"), Anchor.RowName),
			Row->ServerNo, Anchor.ServerNo);
		TestEqual(*FString::Printf(TEXT("row %s Enter"), Anchor.RowName),
			Row->Enter, Anchor.Enter);
		TestEqual(*FString::Printf(TEXT("row %s DistributeIP"), Anchor.RowName),
			Row->DistributeIP, FString(Anchor.DistributeIP));
		TestEqual(*FString::Printf(TEXT("row %s DistributePort"), Anchor.RowName),
			Row->DistributePort, Anchor.DistributePort);
		TestEqual(*FString::Printf(TEXT("row %s ServerName"), Anchor.RowName),
			Row->ServerName, FString(Anchor.ServerName));
	}
	TestNull(TEXT("row 2 is absent"), Table->FindRow<FLXJServerListRow>(
		FName(TEXT("2")), TEXT("LXJ662ServerListTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ662ServerListReaderTest,
	"LingXuJie.ServerList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ662ServerListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJServerListDef>& All = LXJServerLists::All();
	if (!TestEqual(TEXT("reader returns all 3 client rows"), All.Num(), 3))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryIndex"),
			All[Index - 1].EntryIndex <= All[Index].EntryIndex);
	}
	for (const Lxj662ServerListAnchor& Anchor : Lxj662ServerListAnchors)
	{
		const FLXJServerListDef* Found = LXJServerLists::FindByServerNo(Anchor.ServerNo);
		if (!TestNotNull(*FString::Printf(TEXT("FindByServerNo(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByServerNo(%s) EntryIndex"), Anchor.RowName),
			Found->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("FindByServerNo(%s) DistributeIP"), Anchor.RowName),
			Found->DistributeIP, FString(Anchor.DistributeIP));
		TestEqual(*FString::Printf(TEXT("FindByServerNo(%s) DistributePort"), Anchor.RowName),
			Found->DistributePort, Anchor.DistributePort);
		TestEqual(*FString::Printf(TEXT("FindByServerNo(%s) ServerName"), Anchor.RowName),
			Found->ServerName, FString(Anchor.ServerName));
	}
	TestNull(TEXT("ServerNo 2 is not a row"), LXJServerLists::FindByServerNo(2));
	return true;
}

// LXJ-662: light.cfg: 16 rows of four integer tokens. Row name = decimal EntryIndex 0..15.
namespace
{
	struct Lxj662LightCfgAnchor { const TCHAR* RowName; int32 EntryIndex; int32 Value1; int32 Value2; int32 Value3; int32 Value4; };
	const Lxj662LightCfgAnchor Lxj662LightCfgAnchors[] = {
		{ TEXT("0"), 0, 180, 180, 50, 16 },
		{ TEXT("1"), 1, 180, 50, 50, 16 },
		{ TEXT("4"), 4, 180, 180, 180, 16 },
		{ TEXT("15"), 15, 180, 0, 180, 16 },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ662LightCfgTableTest,
	"LingXuJie.LightCfg.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ662LightCfgTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_LightCfg.DT_LightCfg"));
	if (!TestNotNull(TEXT("LightCfg table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 16 client light.cfg rows are present"),
		Table->GetRowMap().Num(), 16);
	for (const Lxj662LightCfgAnchor& Anchor : Lxj662LightCfgAnchors)
	{
		const FLXJLightCfgRow* Row = Table->FindRow<FLXJLightCfgRow>(
			FName(Anchor.RowName), TEXT("LXJ662LightCfgTableTest"), false);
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
		TestEqual(*FString::Printf(TEXT("row %s Value4"), Anchor.RowName),
			Row->Value4, Anchor.Value4);
	}
	TestNull(TEXT("row 16 is absent"), Table->FindRow<FLXJLightCfgRow>(
		FName(TEXT("16")), TEXT("LXJ662LightCfgTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ662LightCfgReaderTest,
	"LingXuJie.LightCfg.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ662LightCfgReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJLightCfgDef>& All = LXJLightCfgs::All();
	if (!TestEqual(TEXT("reader returns all 16 client rows"), All.Num(), 16))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryIndex"),
			All[Index - 1].EntryIndex <= All[Index].EntryIndex);
	}
	for (const Lxj662LightCfgAnchor& Anchor : Lxj662LightCfgAnchors)
	{
		const FLXJLightCfgDef* Found = LXJLightCfgs::FindByEntryIndex(Anchor.EntryIndex);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value1"), Anchor.RowName),
			Found->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value2"), Anchor.RowName),
			Found->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value3"), Anchor.RowName),
			Found->Value3, Anchor.Value3);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Value4"), Anchor.RowName),
			Found->Value4, Anchor.Value4);
	}
	TestNull(TEXT("EntryIndex 16 is not a row"), LXJLightCfgs::FindByEntryIndex(16));
	return true;
}

#endif
