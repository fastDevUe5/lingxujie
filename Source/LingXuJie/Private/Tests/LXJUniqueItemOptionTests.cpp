#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJUniqueItemOption.h"
#include "LXJUniqueItemOptionTable.h"
#include "Engine/DataTable.h"

// LXJ-627: the imported DataTable asset is the contract: the 411 client UniqueItemOptionList.bin
// data rows (20 tab fields: OptionId, ModelFile, WorldModelFile, Flag1, Flag2, MixBaseId,
// Value1..Value14) keyed by the decimal OptionId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJUniqueItemOptionTableTest,
	"LingXuJie.UniqueItemOption.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJUniqueItemOptionTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_UniqueItemOptionList.DT_UniqueItemOptionList"));
	if (!TestNotNull(TEXT("unique item option table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 411 client UniqueItemOptionList.bin data rows are present"),
		Table->GetRowMap().Num(), 411);

	struct FAnchor
	{
		const TCHAR* RowName;
		const TCHAR* ModelFile;
		const TCHAR* WorldModelFile;
		int32 Values[18];
	};
	const FAnchor Anchors[] = {
		{ TEXT("37500"), TEXT("m_gum_v1_general.chx"), TEXT("w_gum_v1_general.chx"),
			{ 37500, 1, 1, 0, 200, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("37505"), TEXT("m_gum_v1_uni.MOD"), TEXT("w_gum_v1_uni.MOD"),
			{ 37505, 1, 0, 0, 150, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("37513"), TEXT("m_gum_v1_uni.MOD"), TEXT("w_gum_v1_uni.MOD"),
			{ 37513, 0, 0, 37500, -50, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("37517"), TEXT("m_gum_v1_bless.chx"), TEXT("w_gum_v1_bless.chx"),
			{ 37517, 1, 1, 0, 220, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("37521"), TEXT("m_gum_v2_general.chx"), TEXT("w_gum_v2_general.chx"),
			{ 37521, 1, 1, 0, 200, 50, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("65166"), TEXT("m65166.chx"), TEXT("w65166.chx"),
			{ 65166, 0, 0, 0, 9, 0, 10, 40, 4, 0, 0, 9, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("65168"), TEXT("m_kwon_v3_bless_L.chx"), TEXT("w_kwon_v3_bless_L.chx"),
			{ 65168, 0, 0, 0, 0, 0, 10, 0, 9, 6, 5, 0, 0, 0, 0, 0, 3, 0 } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJUniqueItemOptionRow* Row = Table->FindRow<FLXJUniqueItemOptionRow>(
			FName(Anchor.RowName), TEXT("UniqueItemOptionTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s OptionId"), *Tag), Row->OptionId, Anchor.Values[0]);
		TestEqual(*FString::Printf(TEXT("%s ModelFile"), *Tag), Row->ModelFile,
			FString(Anchor.ModelFile));
		TestEqual(*FString::Printf(TEXT("%s WorldModelFile"), *Tag), Row->WorldModelFile,
			FString(Anchor.WorldModelFile));
		TestEqual(*FString::Printf(TEXT("%s Flag1"), *Tag), Row->Flag1, Anchor.Values[1]);
		TestEqual(*FString::Printf(TEXT("%s Flag2"), *Tag), Row->Flag2, Anchor.Values[2]);
		TestEqual(*FString::Printf(TEXT("%s MixBaseId"), *Tag), Row->MixBaseId, Anchor.Values[3]);
		TestEqual(*FString::Printf(TEXT("%s Value1"), *Tag), Row->Value1, Anchor.Values[4]);
		TestEqual(*FString::Printf(TEXT("%s Value2"), *Tag), Row->Value2, Anchor.Values[5]);
		TestEqual(*FString::Printf(TEXT("%s Value3"), *Tag), Row->Value3, Anchor.Values[6]);
		TestEqual(*FString::Printf(TEXT("%s Value4"), *Tag), Row->Value4, Anchor.Values[7]);
		TestEqual(*FString::Printf(TEXT("%s Value5"), *Tag), Row->Value5, Anchor.Values[8]);
		TestEqual(*FString::Printf(TEXT("%s Value6"), *Tag), Row->Value6, Anchor.Values[9]);
		TestEqual(*FString::Printf(TEXT("%s Value7"), *Tag), Row->Value7, Anchor.Values[10]);
		TestEqual(*FString::Printf(TEXT("%s Value8"), *Tag), Row->Value8, Anchor.Values[11]);
		TestEqual(*FString::Printf(TEXT("%s Value9"), *Tag), Row->Value9, Anchor.Values[12]);
		TestEqual(*FString::Printf(TEXT("%s Value10"), *Tag), Row->Value10, Anchor.Values[13]);
		TestEqual(*FString::Printf(TEXT("%s Value11"), *Tag), Row->Value11, Anchor.Values[14]);
		TestEqual(*FString::Printf(TEXT("%s Value12"), *Tag), Row->Value12, Anchor.Values[15]);
		TestEqual(*FString::Printf(TEXT("%s Value13"), *Tag), Row->Value13, Anchor.Values[16]);
		TestEqual(*FString::Printf(TEXT("%s Value14"), *Tag), Row->Value14, Anchor.Values[17]);
	}

	int32 BadRowNames = 0;
	TSet<int32> OptionIds;
	TSet<FString> ModelFiles;
	TSet<FString> WorldModelFiles;
	int32 OptionIdMin = MAX_int32;
	int32 OptionIdMax = 0;
	int32 ModelNoFile = 0;
	int32 ModelDOTMod = 0;
	int32 ModelDOTChx = 0;
	int32 WorldNoFile = 0;
	int32 WorldRewrite = 0;
	int32 WorldException = 0;
	TMap<FString, int32> FlagCombinations;
	int32 Flag1Zero = 0;
	int32 Flag2Zero = 0;
	TMap<int32, int32> MixBaseCounts;
	int32 MixBaseBadFlags = 0;
	int32 ValueZeroColumns[2] = { 0, 0 };
	TMap<int32, int32> RowNonZero;
	int32 ValueRangesMin[14];
	int32 ValueRangesMax[14];
	int32 ValueZeroRows[14];
	TSet<int32> ValueDistinct[14];
	for (int32 Index = 0; Index < 14; ++Index)
	{
		ValueRangesMin[Index] = MAX_int32;
		ValueRangesMax[Index] = MIN_int32;
		ValueZeroRows[Index] = 0;
	}

	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJUniqueItemOptionRow* Row = Table->FindRow<FLXJUniqueItemOptionRow>(Pair.Key,
			TEXT("UniqueItemOptionTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->OptionId))
		{
			++BadRowNames;
		}
		OptionIds.Add(Row->OptionId);
		OptionIdMin = FMath::Min(OptionIdMin, Row->OptionId);
		OptionIdMax = FMath::Max(OptionIdMax, Row->OptionId);
		ModelFiles.Add(Row->ModelFile);
		WorldModelFiles.Add(Row->WorldModelFile);
		if (Row->ModelFile == TEXT("nofile"))
		{
			++ModelNoFile;
		}
		else if (Row->ModelFile.EndsWith(TEXT(".MOD")))
		{
			++ModelDOTMod;
		}
		else if (Row->ModelFile.EndsWith(TEXT(".chx")))
		{
			++ModelDOTChx;
		}
		if (Row->WorldModelFile == TEXT("nofile"))
		{
			++WorldNoFile;
		}
		if (Row->ModelFile == TEXT("nofile"))
		{
			if (Row->WorldModelFile == TEXT("nofile"))
			{
				++WorldRewrite; // both nofile: counted with the rewrite rows for the 369+41 check
			}
		}
		else if (Row->WorldModelFile == (TEXT("w_") + Row->ModelFile.Mid(2)))
		{
			++WorldRewrite;
		}
		else if (Row->ModelFile == TEXT("m65166.chx") && Row->WorldModelFile == TEXT("w65166.chx"))
		{
			++WorldException;
		}
		FlagCombinations.FindOrAdd(FString::Printf(TEXT("%d,%d"), Row->Flag1, Row->Flag2))++;
		if (Row->Flag1 == 0)
		{
			++Flag1Zero;
		}
		if (Row->Flag2 == 0)
		{
			++Flag2Zero;
		}
		if (Row->MixBaseId != 0)
		{
			MixBaseCounts.FindOrAdd(Row->MixBaseId)++;
			if (Row->Flag1 != 0 || Row->Flag2 != 0)
			{
				++MixBaseBadFlags;
			}
		}
		if (Row->Value9 == 0)
		{
			++ValueZeroColumns[0];
		}
		if (Row->Value12 == 0)
		{
			++ValueZeroColumns[1];
		}
		const int32 Values[14] = { Row->Value1, Row->Value2, Row->Value3, Row->Value4, Row->Value5,
			Row->Value6, Row->Value7, Row->Value8, Row->Value9, Row->Value10, Row->Value11,
			Row->Value12, Row->Value13, Row->Value14 };
		int32 NonZero = 0;
		for (int32 Index = 0; Index < 14; ++Index)
		{
			if (Values[Index] != 0)
			{
				++NonZero;
			}
			ValueRangesMin[Index] = FMath::Min(ValueRangesMin[Index], Values[Index]);
			ValueRangesMax[Index] = FMath::Max(ValueRangesMax[Index], Values[Index]);
			if (Values[Index] == 0)
			{
				++ValueZeroRows[Index];
			}
			ValueDistinct[Index].Add(Values[Index]);
		}
		RowNonZero.FindOrAdd(NonZero)++;
	}

	TestEqual(TEXT("row names equal the decimal OptionId on all 411 rows"), BadRowNames, 0);
	TestEqual(TEXT("OptionId has 411 distinct values"), OptionIds.Num(), 411);
	TestEqual(TEXT("OptionId minimum"), OptionIdMin, 37500);
	TestEqual(TEXT("OptionId maximum"), OptionIdMax, 65168);
	TestEqual(TEXT("ModelFile has 47 distinct values"), ModelFiles.Num(), 47);
	TestEqual(TEXT("WorldModelFile has 47 distinct values"), WorldModelFiles.Num(), 47);
	TestEqual(TEXT("ModelFile 'nofile' rows"), ModelNoFile, 41);
	TestEqual(TEXT("ModelFile .MOD rows"), ModelDOTMod, 205);
	TestEqual(TEXT("ModelFile .chx rows"), ModelDOTChx, 165);
	TestEqual(TEXT("WorldModelFile 'nofile' rows"), WorldNoFile, 41);
	TestEqual(TEXT("WorldModelFile rewrite rows (41 nofile + 369 w_ rewrite)"), WorldRewrite, 410);
	TestEqual(TEXT("WorldModelFile single exception"), WorldException, 1);
	TestEqual(TEXT("Flag combinations (1,1)"), FlagCombinations.FindRef(TEXT("1,1")), 156);
	TestEqual(TEXT("Flag combinations (1,0)"), FlagCombinations.FindRef(TEXT("1,0")), 108);
	TestEqual(TEXT("Flag combinations (0,0)"), FlagCombinations.FindRef(TEXT("0,0")), 147);
	TestEqual(TEXT("Flag combinations (0,1)"), FlagCombinations.FindRef(TEXT("0,1")), 0);
	TestEqual(TEXT("Flag1 zero rows"), Flag1Zero, 147);
	TestEqual(TEXT("Flag2 zero rows"), Flag2Zero, 255);
	TestEqual(TEXT("MixBaseId distinct non-zero values"), MixBaseCounts.Num(), 18);
	int32 MixBaseRows = 0;
	int32 MixBaseBadEach = 0;
	for (const TPair<int32, int32>& Entry : MixBaseCounts)
	{
		MixBaseRows += Entry.Value;
		if (Entry.Value != 4)
		{
			++MixBaseBadEach;
		}
	}
	TestEqual(TEXT("MixBaseId non-zero rows"), MixBaseRows, 72);
	TestEqual(TEXT("MixBaseId values not on 4 rows each"), MixBaseBadEach, 0);
	TestEqual(TEXT("MixBaseId non-zero rows with Flag1=Flag2=0 check"), MixBaseBadFlags, 0);
	TestEqual(TEXT("Value9 is zero on all 411 rows"), ValueZeroColumns[0], 411);
	TestEqual(TEXT("Value12 is zero on all 411 rows"), ValueZeroColumns[1], 411);

	const int32 ExpectedMin[14] = { -50, -50, 0, -35, -9, -6, -8, -8, 0, -35, -12, 0, 0, 0 };
	const int32 ExpectedMax[14] = { 300, 150, 25, 50, 10, 7, 10, 10, 0, 50, 15, 0, 5, 200 };
	const int32 ExpectedZeros[14] = { 342, 368, 328, 342, 224, 324, 256, 316, 411, 343, 364, 411, 369, 385 };
	const int32 ExpectedDistinct[14] = { 17, 14, 6, 14, 14, 12, 14, 19, 1, 14, 13, 1, 6, 12 };
	int32 BadRanges = 0;
	int32 BadZeros = 0;
	int32 BadDistinct = 0;
	for (int32 Index = 0; Index < 14; ++Index)
	{
		if (ValueRangesMin[Index] != ExpectedMin[Index] || ValueRangesMax[Index] != ExpectedMax[Index])
		{
			++BadRanges;
		}
		if (ValueZeroRows[Index] != ExpectedZeros[Index])
		{
			++BadZeros;
		}
		if (ValueDistinct[Index].Num() != ExpectedDistinct[Index])
		{
			++BadDistinct;
		}
	}
	TestEqual(TEXT("Value1..Value14 ranges match the measured ranges"), BadRanges, 0);
	TestEqual(TEXT("Value1..Value14 zero counts match"), BadZeros, 0);
	TestEqual(TEXT("Value1..Value14 distinct counts match"), BadDistinct, 0);
	TestEqual(TEXT("per-row non-zero count 1"), RowNonZero.FindRef(1), 104);
	TestEqual(TEXT("per-row non-zero count 2"), RowNonZero.FindRef(2), 132);
	TestEqual(TEXT("per-row non-zero count 3"), RowNonZero.FindRef(3), 109);
	TestEqual(TEXT("per-row non-zero count 4"), RowNonZero.FindRef(4), 54);
	TestEqual(TEXT("per-row non-zero count 5"), RowNonZero.FindRef(5), 12);

	const int32 ExpectedMixBaseIds[18] = { 37500, 37521, 37900, 37921, 38300, 38321, 38700, 38721,
		39000, 39021, 39400, 39421, 64971, 64992, 65013, 65034, 65055, 65076 };
	int32 MissingMixBaseIds = 0;
	for (const int32 MixBaseId : ExpectedMixBaseIds)
	{
		if (MixBaseCounts.FindRef(MixBaseId) != 4)
		{
			++MissingMixBaseIds;
		}
	}
	TestEqual(TEXT("all 18 UniqueItemMixList BaseItemId values are present with 4 rows each"),
		MissingMixBaseIds, 0);

	return true;
}

// LXJ-627: the read-only reader returns the same contract, sorted by OptionId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJUniqueItemOptionReaderTest,
	"LingXuJie.UniqueItemOption.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJUniqueItemOptionReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJUniqueItemOptionDef>& All = LXJUniqueItemOptions::All();
	if (!TestEqual(TEXT("reader returns all 411 client rows"), All.Num(), 411))
	{
		return false;
	}
	TestEqual(TEXT("first row OptionId"), All[0].OptionId, 37500);
	TestEqual(TEXT("last row OptionId"), All[410].OptionId, 65168);
	TestEqual(TEXT("first row ModelFile"), All[0].ModelFile, FString(TEXT("m_gum_v1_general.chx")));
	TestEqual(TEXT("first row WorldModelFile"), All[0].WorldModelFile,
		FString(TEXT("w_gum_v1_general.chx")));
	TestEqual(TEXT("first row Flag1"), All[0].Flag1, 1);
	TestEqual(TEXT("first row Flag2"), All[0].Flag2, 1);
	TestEqual(TEXT("first row MixBaseId"), All[0].MixBaseId, 0);
	TestEqual(TEXT("first row Value1"), All[0].Value1, 200);
	TestEqual(TEXT("last row Flag1"), All[410].Flag1, 0);
	TestEqual(TEXT("last row Flag2"), All[410].Flag2, 0);
	TestEqual(TEXT("last row Value3"), All[410].Value3, 10);
	TestEqual(TEXT("last row Value5"), All[410].Value5, 9);
	TestEqual(TEXT("last row Value13"), All[410].Value13, 3);
	TestEqual(TEXT("last row Value14"), All[410].Value14, 0);

	int32 BadOrder = 0;
	int32 Unfindable = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		if (Index > 0 && All[Index - 1].OptionId >= All[Index].OptionId)
		{
			++BadOrder;
		}
		const FLXJUniqueItemOptionDef* Found = LXJUniqueItemOptions::FindByOptionId(All[Index].OptionId);
		if (!Found || Found->OptionId != All[Index].OptionId)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("catalog is sorted ascending by OptionId"), BadOrder, 0);
	TestEqual(TEXT("FindByOptionId finds every catalog row"), Unfindable, 0);

	const FLXJUniqueItemOptionDef* Option37513 = LXJUniqueItemOptions::FindByOptionId(37513);
	if (TestNotNull(TEXT("row 37513 exists"), Option37513))
	{
		TestEqual(TEXT("row 37513 Flag1"), Option37513->Flag1, 0);
		TestEqual(TEXT("row 37513 Flag2"), Option37513->Flag2, 0);
		TestEqual(TEXT("row 37513 MixBaseId"), Option37513->MixBaseId, 37500);
		TestEqual(TEXT("row 37513 Value1"), Option37513->Value1, -50);
		TestEqual(TEXT("row 37513 Value2"), Option37513->Value2, 0);
	}
	const FLXJUniqueItemOptionDef* Option65166 = LXJUniqueItemOptions::FindByOptionId(65166);
	if (TestNotNull(TEXT("row 65166 exists"), Option65166))
	{
		TestEqual(TEXT("row 65166 ModelFile"), Option65166->ModelFile, FString(TEXT("m65166.chx")));
		TestEqual(TEXT("row 65166 WorldModelFile"), Option65166->WorldModelFile,
			FString(TEXT("w65166.chx")));
		TestEqual(TEXT("row 65166 Value1"), Option65166->Value1, 9);
		TestEqual(TEXT("row 65166 Value2"), Option65166->Value2, 0);
		TestEqual(TEXT("row 65166 Value3"), Option65166->Value3, 10);
		TestEqual(TEXT("row 65166 Value4"), Option65166->Value4, 40);
		TestEqual(TEXT("row 65166 Value5"), Option65166->Value5, 4);
		TestEqual(TEXT("row 65166 Value8"), Option65166->Value8, 9);
	}
	const FLXJUniqueItemOptionDef* Option37521 = LXJUniqueItemOptions::FindByOptionId(37521);
	if (TestNotNull(TEXT("row 37521 exists"), Option37521))
	{
		TestEqual(TEXT("row 37521 Value1"), Option37521->Value1, 200);
		TestEqual(TEXT("row 37521 Value2"), Option37521->Value2, 50);
		TestEqual(TEXT("row 37521 Value3"), Option37521->Value3, 0);
	}
	TestNull(TEXT("OptionId 0 is not a row"), LXJUniqueItemOptions::FindByOptionId(0));
	TestNull(TEXT("OptionId 37499 is not a row"), LXJUniqueItemOptions::FindByOptionId(37499));
	TestNull(TEXT("OptionId 65169 is not a row"), LXJUniqueItemOptions::FindByOptionId(65169));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
