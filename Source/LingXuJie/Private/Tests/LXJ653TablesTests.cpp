#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJBRTListN.h"
#include "LXJBRTListNTable.h"
#include "LXJWeatherEffect.h"
#include "LXJWeatherEffectTable.h"
#include "LXJIllusionMaterial.h"
#include "LXJIllusionMaterialTable.h"
#include "LXJPyogukListInfo.h"
#include "LXJPyogukListInfoTable.h"
#include "LXJHideItemLock.h"
#include "LXJHideItemLockTable.h"
#include "Engine/DataTable.h"

// LXJ-653: five small authoritative tables -> five imported DataTables.
// Row names are decimal EntryIndex / EntryId / Value1 / ItemId; column names are
// candidate labels and their meaning is NOT interpreted.

// LXJ-653: BRTList_N.bin: 5 rows x 1 label column (GBK). Row name = decimal EntryIndex 0..4.
namespace
{
	struct Lxj653BRTListNAnchor { int32 EntryIndex; const TCHAR* Label; };
	const Lxj653BRTListNAnchor Lxj653BRTListNAnchors[] = {
		{ 0, TEXT("材料") },
		{ 1, TEXT("恢复") },
		{ 2, TEXT("商城") },
		{ 3, TEXT("装备") },
		{ 4, TEXT("其它") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653BRTListNTableTest,
	"LingXuJie.BRTListN.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653BRTListNTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_BRTList_N.DT_BRTList_N"));
	if (!TestNotNull(TEXT("BRTList_N table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 5 client BRTList_N rows are present"),
		Table->GetRowMap().Num(), 5);
	for (const Lxj653BRTListNAnchor& Anchor : Lxj653BRTListNAnchors)
	{
		const FString RowName = FString::FromInt(Anchor.EntryIndex);
		const FLXJBRTListNRow* Row = Table->FindRow<FLXJBRTListNRow>(
			FName(*RowName), TEXT("LXJ653BRTListNTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.EntryIndex), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d EntryIndex"), Anchor.EntryIndex),
			Row->EntryIndex, Anchor.EntryIndex);
		TestTrue(*FString::Printf(TEXT("row %d Label verbatim"), Anchor.EntryIndex),
			Row->Label.Equals(FString(Anchor.Label), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("row 5 is absent"), Table->FindRow<FLXJBRTListNRow>(
		FName(TEXT("5")), TEXT("LXJ653BRTListNTableTest"), false));
	TestNull(TEXT("row -1 is absent"), Table->FindRow<FLXJBRTListNRow>(
		FName(TEXT("-1")), TEXT("LXJ653BRTListNTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653BRTListNReaderTest,
	"LingXuJie.BRTListN.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653BRTListNReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJBRTListNDef>& All = LXJBRTListN::All();
	if (!TestEqual(TEXT("reader returns all 5 client rows"), All.Num(), 5))
	{
		return false;
	}
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		TestEqual(*FString::Printf(TEXT("row %d EntryIndex"), Index),
			All[Index].EntryIndex, Index);
		const FLXJBRTListNDef* Found = LXJBRTListN::FindByEntryIndex(Index);
		if (TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%d)"), Index), Found))
		{
			TestTrue(*FString::Printf(TEXT("FindByEntryIndex(%d) Label matches All"), Index),
				Found->Label.Equals(All[Index].Label, ESearchCase::CaseSensitive));
		}
	}
	for (const Lxj653BRTListNAnchor& Anchor : Lxj653BRTListNAnchors)
	{
		const FLXJBRTListNDef* Found = LXJBRTListN::FindByEntryIndex(Anchor.EntryIndex);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%d)"), Anchor.EntryIndex), Found))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("FindByEntryIndex(%d) Label verbatim"), Anchor.EntryIndex),
			Found->Label.Equals(FString(Anchor.Label), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("EntryIndex 5 is not a row"), LXJBRTListN::FindByEntryIndex(5));
	TestNull(TEXT("EntryIndex -1 is not a row"), LXJBRTListN::FindByEntryIndex(-1));
	return true;
}

// LXJ-653: WeatherEffect.bin: 2 rows x 1 effect file name column (UTF-8). Row name = decimal EntryIndex 0..1.
namespace
{
	struct Lxj653WeatherEffectAnchor { int32 EntryIndex; const TCHAR* EffectFile; };
	const Lxj653WeatherEffectAnchor Lxj653WeatherEffectAnchors[] = {
		{ 0, TEXT("Snow.chx") },
		{ 1, TEXT("flower.chx") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653WeatherEffectTableTest,
	"LingXuJie.WeatherEffect.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653WeatherEffectTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_WeatherEffect.DT_WeatherEffect"));
	if (!TestNotNull(TEXT("WeatherEffect table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 2 client WeatherEffect rows are present"),
		Table->GetRowMap().Num(), 2);
	for (const Lxj653WeatherEffectAnchor& Anchor : Lxj653WeatherEffectAnchors)
	{
		const FString RowName = FString::FromInt(Anchor.EntryIndex);
		const FLXJWeatherEffectRow* Row = Table->FindRow<FLXJWeatherEffectRow>(
			FName(*RowName), TEXT("LXJ653WeatherEffectTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.EntryIndex), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d EntryIndex"), Anchor.EntryIndex),
			Row->EntryIndex, Anchor.EntryIndex);
		TestTrue(*FString::Printf(TEXT("row %d EffectFile verbatim"), Anchor.EntryIndex),
			Row->EffectFile.Equals(FString(Anchor.EffectFile), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("row 2 is absent"), Table->FindRow<FLXJWeatherEffectRow>(
		FName(TEXT("2")), TEXT("LXJ653WeatherEffectTableTest"), false));
	TestNull(TEXT("row -1 is absent"), Table->FindRow<FLXJWeatherEffectRow>(
		FName(TEXT("-1")), TEXT("LXJ653WeatherEffectTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653WeatherEffectReaderTest,
	"LingXuJie.WeatherEffect.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653WeatherEffectReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJWeatherEffectDef>& All = LXJWeatherEffects::All();
	if (!TestEqual(TEXT("reader returns all 2 client rows"), All.Num(), 2))
	{
		return false;
	}
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		TestEqual(*FString::Printf(TEXT("row %d EntryIndex"), Index),
			All[Index].EntryIndex, Index);
		const FLXJWeatherEffectDef* Found = LXJWeatherEffects::FindByEntryIndex(Index);
		if (TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%d)"), Index), Found))
		{
			TestTrue(*FString::Printf(TEXT("FindByEntryIndex(%d) EffectFile matches All"), Index),
				Found->EffectFile.Equals(All[Index].EffectFile, ESearchCase::CaseSensitive));
		}
	}
	for (const Lxj653WeatherEffectAnchor& Anchor : Lxj653WeatherEffectAnchors)
	{
		const FLXJWeatherEffectDef* Found = LXJWeatherEffects::FindByEntryIndex(Anchor.EntryIndex);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%d)"), Anchor.EntryIndex), Found))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("FindByEntryIndex(%d) EffectFile verbatim"), Anchor.EntryIndex),
			Found->EffectFile.Equals(FString(Anchor.EffectFile), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("EntryIndex 2 is not a row"), LXJWeatherEffects::FindByEntryIndex(2));
	TestNull(TEXT("EntryIndex -1 is not a row"), LXJWeatherEffects::FindByEntryIndex(-1));
	return true;
}

// LXJ-653: IllusionMaterial.bin: 2 rows x 6 tab columns (UTF-8). Row name = decimal EntryId 1..2.
namespace
{
	struct Lxj653IllusionMaterialAnchor { int32 EntryId; const TCHAR* TextureFile; const TCHAR* ColorRGBA; const TCHAR* BlendMode; };
	const Lxj653IllusionMaterialAnchor Lxj653IllusionMaterialAnchors[] = {
		{ 1, TEXT("arrow_red.tga"), TEXT("255 255 255 255"), TEXT("ADDITIVE") },
		{ 2, TEXT("arrow_blue.tga"), TEXT("255 255 255 255"), TEXT("ADDITIVE") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653IllusionMaterialTableTest,
	"LingXuJie.IllusionMaterial.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653IllusionMaterialTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_IllusionMaterial.DT_IllusionMaterial"));
	if (!TestNotNull(TEXT("IllusionMaterial table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 2 client IllusionMaterial rows are present"),
		Table->GetRowMap().Num(), 2);
	for (const Lxj653IllusionMaterialAnchor& Anchor : Lxj653IllusionMaterialAnchors)
	{
		const FString RowName = FString::FromInt(Anchor.EntryId);
		const FLXJIllusionMaterialRow* Row = Table->FindRow<FLXJIllusionMaterialRow>(
			FName(*RowName), TEXT("LXJ653IllusionMaterialTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.EntryId), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d EntryId"), Anchor.EntryId),
			Row->EntryId, Anchor.EntryId);
		TestTrue(*FString::Printf(TEXT("row %d TextureFile verbatim"), Anchor.EntryId),
			Row->TextureFile.Equals(FString(Anchor.TextureFile), ESearchCase::CaseSensitive));
		TestTrue(*FString::Printf(TEXT("row %d Empty2 is empty"), Anchor.EntryId),
			Row->Empty2.IsEmpty());
		TestTrue(*FString::Printf(TEXT("row %d ColorRGBA verbatim"), Anchor.EntryId),
			Row->ColorRGBA.Equals(FString(Anchor.ColorRGBA), ESearchCase::CaseSensitive));
		TestTrue(*FString::Printf(TEXT("row %d Empty4 is empty"), Anchor.EntryId),
			Row->Empty4.IsEmpty());
		TestTrue(*FString::Printf(TEXT("row %d BlendMode verbatim"), Anchor.EntryId),
			Row->BlendMode.Equals(FString(Anchor.BlendMode), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("row 3 is absent"), Table->FindRow<FLXJIllusionMaterialRow>(
		FName(TEXT("3")), TEXT("LXJ653IllusionMaterialTableTest"), false));
	TestNull(TEXT("row 0 is absent"), Table->FindRow<FLXJIllusionMaterialRow>(
		FName(TEXT("0")), TEXT("LXJ653IllusionMaterialTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653IllusionMaterialReaderTest,
	"LingXuJie.IllusionMaterial.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653IllusionMaterialReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJIllusionMaterialDef>& All = LXJIllusionMaterials::All();
	if (!TestEqual(TEXT("reader returns all 2 client rows"), All.Num(), 2))
	{
		return false;
	}
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		TestEqual(*FString::Printf(TEXT("row %d EntryId"), Index + 1),
			All[Index].EntryId, Index + 1);
		const FLXJIllusionMaterialDef* Found = LXJIllusionMaterials::FindByEntryId(Index + 1);
		if (TestNotNull(*FString::Printf(TEXT("FindByEntryId(%d)"), Index + 1), Found))
		{
			TestTrue(*FString::Printf(TEXT("FindByEntryId(%d) TextureFile matches All"), Index + 1),
				Found->TextureFile.Equals(All[Index].TextureFile, ESearchCase::CaseSensitive));
		}
	}
	for (const Lxj653IllusionMaterialAnchor& Anchor : Lxj653IllusionMaterialAnchors)
	{
		const FLXJIllusionMaterialDef* Found = LXJIllusionMaterials::FindByEntryId(Anchor.EntryId);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryId(%d)"), Anchor.EntryId), Found))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("FindByEntryId(%d) TextureFile verbatim"), Anchor.EntryId),
			Found->TextureFile.Equals(FString(Anchor.TextureFile), ESearchCase::CaseSensitive));
		TestTrue(*FString::Printf(TEXT("FindByEntryId(%d) Empty2 is empty"), Anchor.EntryId),
			Found->Empty2.IsEmpty());
		TestTrue(*FString::Printf(TEXT("FindByEntryId(%d) ColorRGBA verbatim"), Anchor.EntryId),
			Found->ColorRGBA.Equals(FString(Anchor.ColorRGBA), ESearchCase::CaseSensitive));
		TestTrue(*FString::Printf(TEXT("FindByEntryId(%d) Empty4 is empty"), Anchor.EntryId),
			Found->Empty4.IsEmpty());
		TestTrue(*FString::Printf(TEXT("FindByEntryId(%d) BlendMode verbatim"), Anchor.EntryId),
			Found->BlendMode.Equals(FString(Anchor.BlendMode), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("EntryId 3 is not a row"), LXJIllusionMaterials::FindByEntryId(3));
	TestNull(TEXT("EntryId 0 is not a row"), LXJIllusionMaterials::FindByEntryId(0));
	return true;
}

// LXJ-653: PyogukListInfo.bin: 5 rows x 2 space-separated decimal integers (UTF-8). Row name = decimal Value1.
namespace
{
	struct Lxj653PyogukListInfoAnchor { int64 Value1; int32 Value2; };
	const Lxj653PyogukListInfoAnchor Lxj653PyogukListInfoAnchors[] = {
		{ static_cast<int64>(10000000), 10000 },
		{ static_cast<int64>(50000000), 100000 },
		{ static_cast<int64>(500000000), 0 },
		{ static_cast<int64>(1000000000), 0 },
		{ static_cast<int64>(4000000000), 0 },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653PyogukListInfoTableTest,
	"LingXuJie.PyogukListInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653PyogukListInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_PyogukListInfo.DT_PyogukListInfo"));
	if (!TestNotNull(TEXT("PyogukListInfo table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 5 client PyogukListInfo rows are present"),
		Table->GetRowMap().Num(), 5);
	for (const Lxj653PyogukListInfoAnchor& Anchor : Lxj653PyogukListInfoAnchors)
	{
		const FString RowName = FString::Printf(TEXT("%lld"), Anchor.Value1);
		const FLXJPyogukListInfoRow* Row = Table->FindRow<FLXJPyogukListInfoRow>(
			FName(*RowName), TEXT("LXJ653PyogukListInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %lld exists"), Anchor.Value1), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %lld Value1"), Anchor.Value1),
			Row->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("row %lld Value2"), Anchor.Value1),
			Row->Value2, Anchor.Value2);
	}
	TestNull(TEXT("row 1 is absent"), Table->FindRow<FLXJPyogukListInfoRow>(
		FName(TEXT("1")), TEXT("LXJ653PyogukListInfoTableTest"), false));
	TestNull(TEXT("row 0 is absent"), Table->FindRow<FLXJPyogukListInfoRow>(
		FName(TEXT("0")), TEXT("LXJ653PyogukListInfoTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653PyogukListInfoReaderTest,
	"LingXuJie.PyogukListInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653PyogukListInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJPyogukListInfoDef>& All = LXJPyogukListInfos::All();
	if (!TestEqual(TEXT("reader returns all 5 client rows"), All.Num(), 5))
	{
		return false;
	}
	for (const Lxj653PyogukListInfoAnchor& Anchor : Lxj653PyogukListInfoAnchors)
	{
		const FLXJPyogukListInfoDef* Found = LXJPyogukListInfos::FindByValue1(Anchor.Value1);
		if (!TestNotNull(*FString::Printf(TEXT("FindByValue1(%lld)"), Anchor.Value1), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByValue1(%lld) Value2"), Anchor.Value1),
			Found->Value2, Anchor.Value2);
	}
	TestNull(TEXT("Value1 1 is not a row"), LXJPyogukListInfos::FindByValue1(static_cast<int64>(1)));
	TestNull(TEXT("Value1 0 is not a row"), LXJPyogukListInfos::FindByValue1(static_cast<int64>(0)));
	return true;
}

// LXJ-653: hideitemlock.bin: 22 rows x 1 decimal item id column (UTF-8). Row name = decimal ItemId.
namespace
{
	const int32 Lxj653HideItemLockAnchors[] = {
		35001, 35002, 55301, 55302, 55303, 55304, 55331, 55352, 55354, 55355, 55357, 55360, 55362, 55365, 55371, 55383, 55386, 55631, 55632, 55901, 55902, 55903,
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653HideItemLockTableTest,
	"LingXuJie.HideItemLock.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653HideItemLockTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_HideItemLock.DT_HideItemLock"));
	if (!TestNotNull(TEXT("hideitemlock table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 22 client hideitemlock rows are present"),
		Table->GetRowMap().Num(), 22);
	for (const int32 Expected : Lxj653HideItemLockAnchors)
	{
		const FString RowName = FString::FromInt(Expected);
		const FLXJHideItemLockRow* Row = Table->FindRow<FLXJHideItemLockRow>(
			FName(*RowName), TEXT("LXJ653HideItemLockTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Expected), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d ItemId"), Expected),
			Row->ItemId, Expected);
	}
	TestNull(TEXT("row 1 is absent"), Table->FindRow<FLXJHideItemLockRow>(
		FName(TEXT("1")), TEXT("LXJ653HideItemLockTableTest"), false));
	TestNull(TEXT("row 35000 is absent"), Table->FindRow<FLXJHideItemLockRow>(
		FName(TEXT("35000")), TEXT("LXJ653HideItemLockTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ653HideItemLockReaderTest,
	"LingXuJie.HideItemLock.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ653HideItemLockReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJHideItemLockDef>& All = LXJHideItemLocks::All();
	if (!TestEqual(TEXT("reader returns all 22 client rows"), All.Num(), 22))
	{
		return false;
	}
	for (const int32 Expected : Lxj653HideItemLockAnchors)
	{
		const FLXJHideItemLockDef* Found = LXJHideItemLocks::FindByItemId(Expected);
		if (TestNotNull(*FString::Printf(TEXT("FindByItemId(%d)"), Expected), Found))
		{
			TestEqual(*FString::Printf(TEXT("FindByItemId(%d) ItemId"), Expected),
				Found->ItemId, Expected);
		}
	}
	TestNull(TEXT("ItemId 1 is not a row"), LXJHideItemLocks::FindByItemId(1));
	TestNull(TEXT("ItemId 35000 is not a row"), LXJHideItemLocks::FindByItemId(35000));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
