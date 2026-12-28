#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJTitanList.h"
#include "LXJTitanListTable.h"
#include "Engine/DataTable.h"

namespace LXJTitanListTest
{
	// 94 string tokens per row: EntryId, DisplayName, ChxName, ModName, Value1..Value90.
	void FlattenValueRow(const FLXJTitanListRow& Row, TArray<FString>& Out)
	{
		Out.Reset();
		Out.Add(FString::FromInt(Row.EntryId));
		Out.Add(Row.DisplayName);
		Out.Add(Row.ChxName);
		Out.Add(Row.ModName);
		Out.Add(FString::FromInt(Row.Value1));
		Out.Add(FString::FromInt(Row.Value2));
		Out.Add(FString::FromInt(Row.Value3));
		Out.Add(FString::FromInt(Row.Value4));
		Out.Add(FString::FromInt(Row.Value5));
		Out.Add(FString::FromInt(Row.Value6));
		Out.Add(FString::FromInt(Row.Value7));
		Out.Add(FString::FromInt(Row.Value8));
		Out.Add(FString::FromInt(Row.Value9));
		Out.Add(FString::FromInt(Row.Value10));
		Out.Add(FString::FromInt(Row.Value11));
		Out.Add(FString::FromInt(Row.Value12));
		Out.Add(FString::FromInt(Row.Value13));
		Out.Add(FString::FromInt(Row.Value14));
		Out.Add(FString::FromInt(Row.Value15));
		Out.Add(FString::FromInt(Row.Value16));
		Out.Add(FString::FromInt(Row.Value17));
		Out.Add(FString::FromInt(Row.Value18));
		Out.Add(FString::FromInt(Row.Value19));
		Out.Add(FString::FromInt(Row.Value20));
		Out.Add(FString::FromInt(Row.Value21));
		Out.Add(FString::FromInt(Row.Value22));
		Out.Add(FString::FromInt(Row.Value23));
		Out.Add(FString::FromInt(Row.Value24));
		Out.Add(FString::FromInt(Row.Value25));
		Out.Add(FString::FromInt(Row.Value26));
		Out.Add(FString::FromInt(Row.Value27));
		Out.Add(FString::FromInt(Row.Value28));
		Out.Add(FString::FromInt(Row.Value29));
		Out.Add(FString::FromInt(Row.Value30));
		Out.Add(FString::FromInt(Row.Value31));
		Out.Add(FString::FromInt(Row.Value32));
		Out.Add(FString::FromInt(Row.Value33));
		Out.Add(FString::FromInt(Row.Value34));
		Out.Add(FString::FromInt(Row.Value35));
		Out.Add(FString::FromInt(Row.Value36));
		Out.Add(FString::FromInt(Row.Value37));
		Out.Add(FString::FromInt(Row.Value38));
		Out.Add(FString::FromInt(Row.Value39));
		Out.Add(FString::FromInt(Row.Value40));
		Out.Add(FString::FromInt(Row.Value41));
		Out.Add(FString::FromInt(Row.Value42));
		Out.Add(FString::FromInt(Row.Value43));
		Out.Add(FString::FromInt(Row.Value44));
		Out.Add(FString::FromInt(Row.Value45));
		Out.Add(FString::FromInt(Row.Value46));
		Out.Add(FString::FromInt(Row.Value47));
		Out.Add(FString::FromInt(Row.Value48));
		Out.Add(FString::FromInt(Row.Value49));
		Out.Add(FString::FromInt(Row.Value50));
		Out.Add(FString::FromInt(Row.Value51));
		Out.Add(FString::FromInt(Row.Value52));
		Out.Add(FString::FromInt(Row.Value53));
		Out.Add(FString::FromInt(Row.Value54));
		Out.Add(FString::FromInt(Row.Value55));
		Out.Add(FString::FromInt(Row.Value56));
		Out.Add(FString::FromInt(Row.Value57));
		Out.Add(FString::FromInt(Row.Value58));
		Out.Add(FString::FromInt(Row.Value59));
		Out.Add(FString::FromInt(Row.Value60));
		Out.Add(FString::FromInt(Row.Value61));
		Out.Add(FString::FromInt(Row.Value62));
		Out.Add(FString::FromInt(Row.Value63));
		Out.Add(FString::FromInt(Row.Value64));
		Out.Add(FString::FromInt(Row.Value65));
		Out.Add(FString::FromInt(Row.Value66));
		Out.Add(FString::FromInt(Row.Value67));
		Out.Add(FString::FromInt(Row.Value68));
		Out.Add(FString::FromInt(Row.Value69));
		Out.Add(FString::FromInt(Row.Value70));
		Out.Add(FString::FromInt(Row.Value71));
		Out.Add(FString::FromInt(Row.Value72));
		Out.Add(FString::FromInt(Row.Value73));
		Out.Add(FString::FromInt(Row.Value74));
		Out.Add(FString::FromInt(Row.Value75));
		Out.Add(FString::FromInt(Row.Value76));
		Out.Add(FString::FromInt(Row.Value77));
		Out.Add(FString::FromInt(Row.Value78));
		Out.Add(FString::FromInt(Row.Value79));
		Out.Add(FString::FromInt(Row.Value80));
		Out.Add(FString::FromInt(Row.Value81));
		Out.Add(FString::FromInt(Row.Value82));
		Out.Add(FString::FromInt(Row.Value83));
		Out.Add(FString::FromInt(Row.Value84));
		Out.Add(FString::FromInt(Row.Value85));
		Out.Add(FString::FromInt(Row.Value86));
		Out.Add(FString::FromInt(Row.Value87));
		Out.Add(FString::FromInt(Row.Value88));
		Out.Add(FString::FromInt(Row.Value89));
		Out.Add(FString::FromInt(Row.Value90));
	}

	void FlattenDef(const FLXJTitanListDef& Def, TArray<FString>& Out)
	{
		Out.Reset();
		Out.Add(FString::FromInt(Def.EntryId));
		Out.Add(Def.DisplayName);
		Out.Add(Def.ChxName);
		Out.Add(Def.ModName);
		Out.Add(FString::FromInt(Def.Value1));
		Out.Add(FString::FromInt(Def.Value2));
		Out.Add(FString::FromInt(Def.Value3));
		Out.Add(FString::FromInt(Def.Value4));
		Out.Add(FString::FromInt(Def.Value5));
		Out.Add(FString::FromInt(Def.Value6));
		Out.Add(FString::FromInt(Def.Value7));
		Out.Add(FString::FromInt(Def.Value8));
		Out.Add(FString::FromInt(Def.Value9));
		Out.Add(FString::FromInt(Def.Value10));
		Out.Add(FString::FromInt(Def.Value11));
		Out.Add(FString::FromInt(Def.Value12));
		Out.Add(FString::FromInt(Def.Value13));
		Out.Add(FString::FromInt(Def.Value14));
		Out.Add(FString::FromInt(Def.Value15));
		Out.Add(FString::FromInt(Def.Value16));
		Out.Add(FString::FromInt(Def.Value17));
		Out.Add(FString::FromInt(Def.Value18));
		Out.Add(FString::FromInt(Def.Value19));
		Out.Add(FString::FromInt(Def.Value20));
		Out.Add(FString::FromInt(Def.Value21));
		Out.Add(FString::FromInt(Def.Value22));
		Out.Add(FString::FromInt(Def.Value23));
		Out.Add(FString::FromInt(Def.Value24));
		Out.Add(FString::FromInt(Def.Value25));
		Out.Add(FString::FromInt(Def.Value26));
		Out.Add(FString::FromInt(Def.Value27));
		Out.Add(FString::FromInt(Def.Value28));
		Out.Add(FString::FromInt(Def.Value29));
		Out.Add(FString::FromInt(Def.Value30));
		Out.Add(FString::FromInt(Def.Value31));
		Out.Add(FString::FromInt(Def.Value32));
		Out.Add(FString::FromInt(Def.Value33));
		Out.Add(FString::FromInt(Def.Value34));
		Out.Add(FString::FromInt(Def.Value35));
		Out.Add(FString::FromInt(Def.Value36));
		Out.Add(FString::FromInt(Def.Value37));
		Out.Add(FString::FromInt(Def.Value38));
		Out.Add(FString::FromInt(Def.Value39));
		Out.Add(FString::FromInt(Def.Value40));
		Out.Add(FString::FromInt(Def.Value41));
		Out.Add(FString::FromInt(Def.Value42));
		Out.Add(FString::FromInt(Def.Value43));
		Out.Add(FString::FromInt(Def.Value44));
		Out.Add(FString::FromInt(Def.Value45));
		Out.Add(FString::FromInt(Def.Value46));
		Out.Add(FString::FromInt(Def.Value47));
		Out.Add(FString::FromInt(Def.Value48));
		Out.Add(FString::FromInt(Def.Value49));
		Out.Add(FString::FromInt(Def.Value50));
		Out.Add(FString::FromInt(Def.Value51));
		Out.Add(FString::FromInt(Def.Value52));
		Out.Add(FString::FromInt(Def.Value53));
		Out.Add(FString::FromInt(Def.Value54));
		Out.Add(FString::FromInt(Def.Value55));
		Out.Add(FString::FromInt(Def.Value56));
		Out.Add(FString::FromInt(Def.Value57));
		Out.Add(FString::FromInt(Def.Value58));
		Out.Add(FString::FromInt(Def.Value59));
		Out.Add(FString::FromInt(Def.Value60));
		Out.Add(FString::FromInt(Def.Value61));
		Out.Add(FString::FromInt(Def.Value62));
		Out.Add(FString::FromInt(Def.Value63));
		Out.Add(FString::FromInt(Def.Value64));
		Out.Add(FString::FromInt(Def.Value65));
		Out.Add(FString::FromInt(Def.Value66));
		Out.Add(FString::FromInt(Def.Value67));
		Out.Add(FString::FromInt(Def.Value68));
		Out.Add(FString::FromInt(Def.Value69));
		Out.Add(FString::FromInt(Def.Value70));
		Out.Add(FString::FromInt(Def.Value71));
		Out.Add(FString::FromInt(Def.Value72));
		Out.Add(FString::FromInt(Def.Value73));
		Out.Add(FString::FromInt(Def.Value74));
		Out.Add(FString::FromInt(Def.Value75));
		Out.Add(FString::FromInt(Def.Value76));
		Out.Add(FString::FromInt(Def.Value77));
		Out.Add(FString::FromInt(Def.Value78));
		Out.Add(FString::FromInt(Def.Value79));
		Out.Add(FString::FromInt(Def.Value80));
		Out.Add(FString::FromInt(Def.Value81));
		Out.Add(FString::FromInt(Def.Value82));
		Out.Add(FString::FromInt(Def.Value83));
		Out.Add(FString::FromInt(Def.Value84));
		Out.Add(FString::FromInt(Def.Value85));
		Out.Add(FString::FromInt(Def.Value86));
		Out.Add(FString::FromInt(Def.Value87));
		Out.Add(FString::FromInt(Def.Value88));
		Out.Add(FString::FromInt(Def.Value89));
		Out.Add(FString::FromInt(Def.Value90));
	}

	void CollectValues(const FLXJTitanListRow& Row, TArray<int32>& Out)
	{
		Out.Reset();
		Out.Add(Row.Value1);
		Out.Add(Row.Value2);
		Out.Add(Row.Value3);
		Out.Add(Row.Value4);
		Out.Add(Row.Value5);
		Out.Add(Row.Value6);
		Out.Add(Row.Value7);
		Out.Add(Row.Value8);
		Out.Add(Row.Value9);
		Out.Add(Row.Value10);
		Out.Add(Row.Value11);
		Out.Add(Row.Value12);
		Out.Add(Row.Value13);
		Out.Add(Row.Value14);
		Out.Add(Row.Value15);
		Out.Add(Row.Value16);
		Out.Add(Row.Value17);
		Out.Add(Row.Value18);
		Out.Add(Row.Value19);
		Out.Add(Row.Value20);
		Out.Add(Row.Value21);
		Out.Add(Row.Value22);
		Out.Add(Row.Value23);
		Out.Add(Row.Value24);
		Out.Add(Row.Value25);
		Out.Add(Row.Value26);
		Out.Add(Row.Value27);
		Out.Add(Row.Value28);
		Out.Add(Row.Value29);
		Out.Add(Row.Value30);
		Out.Add(Row.Value31);
		Out.Add(Row.Value32);
		Out.Add(Row.Value33);
		Out.Add(Row.Value34);
		Out.Add(Row.Value35);
		Out.Add(Row.Value36);
		Out.Add(Row.Value37);
		Out.Add(Row.Value38);
		Out.Add(Row.Value39);
		Out.Add(Row.Value40);
		Out.Add(Row.Value41);
		Out.Add(Row.Value42);
		Out.Add(Row.Value43);
		Out.Add(Row.Value44);
		Out.Add(Row.Value45);
		Out.Add(Row.Value46);
		Out.Add(Row.Value47);
		Out.Add(Row.Value48);
		Out.Add(Row.Value49);
		Out.Add(Row.Value50);
		Out.Add(Row.Value51);
		Out.Add(Row.Value52);
		Out.Add(Row.Value53);
		Out.Add(Row.Value54);
		Out.Add(Row.Value55);
		Out.Add(Row.Value56);
		Out.Add(Row.Value57);
		Out.Add(Row.Value58);
		Out.Add(Row.Value59);
		Out.Add(Row.Value60);
		Out.Add(Row.Value61);
		Out.Add(Row.Value62);
		Out.Add(Row.Value63);
		Out.Add(Row.Value64);
		Out.Add(Row.Value65);
		Out.Add(Row.Value66);
		Out.Add(Row.Value67);
		Out.Add(Row.Value68);
		Out.Add(Row.Value69);
		Out.Add(Row.Value70);
		Out.Add(Row.Value71);
		Out.Add(Row.Value72);
		Out.Add(Row.Value73);
		Out.Add(Row.Value74);
		Out.Add(Row.Value75);
		Out.Add(Row.Value76);
		Out.Add(Row.Value77);
		Out.Add(Row.Value78);
		Out.Add(Row.Value79);
		Out.Add(Row.Value80);
		Out.Add(Row.Value81);
		Out.Add(Row.Value82);
		Out.Add(Row.Value83);
		Out.Add(Row.Value84);
		Out.Add(Row.Value85);
		Out.Add(Row.Value86);
		Out.Add(Row.Value87);
		Out.Add(Row.Value88);
		Out.Add(Row.Value89);
		Out.Add(Row.Value90);
	}
}

// LXJ-640: the imported DataTable asset is the contract: the 20 client TitanList.bin rows
// (row name = decimal EntryId; 4 string columns + 90 literal integer columns).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanListTableTest,
	"LingXuJie.TitanList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_TitanList.DT_TitanList"));
	if (!TestNotNull(TEXT("titan list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 20 client TitanList.bin rows are present"),
		Table->GetRowMap().Num(), 20);

	struct FAnchor
	{
		const TCHAR* RowName;
		const TCHAR* Expected[94];
	};
	const TArray<FAnchor> Anchors = {
		{ TEXT("1"), { TEXT("1"), TEXT("\ube0c\ub860\uc988"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("150"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("100"), TEXT("50"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("180000"), TEXT("2820000"), TEXT("10000"), TEXT("150"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("200"), TEXT("60"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("200000"), TEXT("2790000"), TEXT("10000"), TEXT("150"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("300"), TEXT("80"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("220000"), TEXT("2760000"), TEXT("10000") } },
		{ TEXT("2"), { TEXT("2"), TEXT("\uc2e4\ubc84"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("160"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("5"), TEXT("5"),
			TEXT("5"), TEXT("5"), TEXT("250"), TEXT("120"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("210000"), TEXT("3000000"), TEXT("9000"), TEXT("160"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("6"), TEXT("6"),
			TEXT("6"), TEXT("6"), TEXT("360"), TEXT("150"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("235000"), TEXT("2970000"), TEXT("9000"), TEXT("160"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("7"), TEXT("7"),
			TEXT("7"), TEXT("7"), TEXT("470"), TEXT("180"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("260000"), TEXT("2880000"), TEXT("9000") } },
		{ TEXT("4"), { TEXT("4"), TEXT("\ud06c\ub9ac\uc2a4\ud0c8"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("180"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("16"), TEXT("16"),
			TEXT("16"), TEXT("16"), TEXT("750"), TEXT("400"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("320000"), TEXT("3280000"), TEXT("7000"), TEXT("180"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("18"), TEXT("18"),
			TEXT("18"), TEXT("18"), TEXT("950"), TEXT("500"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("350000"), TEXT("3240000"), TEXT("7000") } },
		{ TEXT("13"), { TEXT("13"), TEXT("\ub808\ub4dc"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("220"), TEXT("140"),
			TEXT("140"), TEXT("140"), TEXT("1"), TEXT("310"), TEXT("0"), TEXT("7"),
			TEXT("0"), TEXT("0"), TEXT("250"), TEXT("150"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("70"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("195000"), TEXT("3000000"), TEXT("9000"), TEXT("220"), TEXT("140"),
			TEXT("140"), TEXT("140"), TEXT("1"), TEXT("310"), TEXT("0"), TEXT("8"),
			TEXT("0"), TEXT("0"), TEXT("350"), TEXT("200"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("80"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("230000"), TEXT("2980000"), TEXT("8000"), TEXT("220"), TEXT("140"),
			TEXT("140"), TEXT("140"), TEXT("1"), TEXT("310"), TEXT("0"), TEXT("9"),
			TEXT("0"), TEXT("0"), TEXT("700"), TEXT("320"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("90"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("265000"), TEXT("2960000"), TEXT("7000") } },
		{ TEXT("20"), { TEXT("20"), TEXT("\uac00\uc774\uc544"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("190"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("32"), TEXT("0"), TEXT("2000"), TEXT("400"), TEXT("800"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("360000"), TEXT("3360000"), TEXT("8000"), TEXT("190"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("35"), TEXT("0"), TEXT("2500"), TEXT("470"), TEXT("1000"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("400000"), TEXT("3300000"), TEXT("7000") } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJTitanListRow* Row = Table->FindRow<FLXJTitanListRow>(
			FName(Anchor.RowName), TEXT("TitanListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TArray<FString> Actual;
		LXJTitanListTest::FlattenValueRow(*Row, Actual);
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		for (int32 Index = 0; Index < 94; ++Index)
		{
			TestEqual(*FString::Printf(TEXT("%s token[%d]"), *Tag, Index),
				Actual[Index], FString(Anchor.Expected[Index]));
		}
	}

	int32 BadRowNames = 0;
	int32 EntryIdMin = MAX_int32;
	int32 EntryIdMax = 0;
	TSet<int32> EntryIds;
	TSet<FString> NameSet;
	int32 WrongChx = 0;
	int32 WrongMod = 0;
	int32 MaxValue = 0;
	TArray<int32> Block1AllZeroIds;
	int32 EqualCells = 0;
	int32 LeadCellsEqual = 0;
	// Column 0 of the CSV (the row name) must equal the decimal EntryId on every row.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJTitanListRow* Row = Table->FindRow<FLXJTitanListRow>(
			Pair.Key, TEXT("TitanListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (!Pair.Key.ToString().Equals(FString::FromInt(Row->EntryId), ESearchCase::CaseSensitive))
		{
			++BadRowNames;
		}
		EntryIds.Add(Row->EntryId);
		EntryIdMin = FMath::Min(EntryIdMin, Row->EntryId);
		EntryIdMax = FMath::Max(EntryIdMax, Row->EntryId);
		NameSet.Add(Row->DisplayName);
		if (!Row->ChxName.Equals(TEXT("titan_b.chx"), ESearchCase::CaseSensitive))
		{
			++WrongChx;
		}
		if (!Row->ModName.Equals(TEXT("t_bone_h01_lod2.mod"), ESearchCase::CaseSensitive))
		{
			++WrongMod;
		}
		TArray<int32> Values;
		LXJTitanListTest::CollectValues(*Row, Values);
		for (const int32 Value : Values)
		{
			MaxValue = FMath::Max(MaxValue, Value);
		}
		bool bBlock1AllZero = true;
		for (int32 Pos = 0; Pos < 30; ++Pos)
		{
			if (Values[Pos] != 0)
			{
				bBlock1AllZero = false;
			}
			if (Values[30 + Pos] == Values[60 + Pos])
			{
				++EqualCells;
				if (Pos < 6)
				{
					++LeadCellsEqual;
				}
			}
		}
		if (bBlock1AllZero)
		{
			Block1AllZeroIds.Add(Row->EntryId);
		}
	}
	TestEqual(TEXT("row names equal the decimal EntryId on all 20 rows"), BadRowNames, 0);
	TestEqual(TEXT("EntryId has 20 distinct values"), EntryIds.Num(), 20);
	TestEqual(TEXT("EntryId minimum"), EntryIdMin, 1);
	TestEqual(TEXT("EntryId maximum"), EntryIdMax, 20);
	TestEqual(TEXT("DisplayName has 20 distinct values"), NameSet.Num(), 20);
	TestEqual(TEXT("ChxName is titan_b.chx on all 20 rows"), WrongChx, 0);
	TestEqual(TEXT("ModName is t_bone_h01_lod2.mod on all 20 rows"), WrongMod, 0);
	TestEqual(TEXT("maximum literal Value is 3420000"), MaxValue, 3420000);
	TestEqual(TEXT("exactly 5 rows have block 1 all zero"), Block1AllZeroIds.Num(), 5);
	Block1AllZeroIds.Sort();
	const TArray<int32> ExpectedBlock1AllZeroIds = { 4, 8, 12, 16, 20 };
	TestEqual(TEXT("block 1 all-zero rows"), Block1AllZeroIds, ExpectedBlock1AllZeroIds);
	TestEqual(TEXT("block 2 vs block 3 equal cells"), EqualCells, 471);
	TestEqual(TEXT("block 2 vs block 3 equal on the 6 lead positions"), LeadCellsEqual, 120);

	TestEqual(TEXT("EntryId 1 exists"), Table->FindRow<FLXJTitanListRow>(
		FName(TEXT("1")), TEXT("TitanListTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("EntryId 20 exists"), Table->FindRow<FLXJTitanListRow>(
		FName(TEXT("20")), TEXT("TitanListTableTest"), false) != nullptr ? 1 : 0, 1);
	TestEqual(TEXT("EntryId 0 is not a row"), Table->FindRow<FLXJTitanListRow>(
		FName(TEXT("0")), TEXT("TitanListTableTest"), false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("EntryId 21 is not a row"), Table->FindRow<FLXJTitanListRow>(
		FName(TEXT("21")), TEXT("TitanListTableTest"), false) != nullptr ? 1 : 0, 0);

	return true;
}

// LXJ-640: the read-only reader returns the same contract in ascending EntryId order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanListReaderTest,
	"LingXuJie.TitanList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJTitanListDef>& All = LXJTitanLists::All();
	if (!TestEqual(TEXT("reader returns all 20 client rows"), All.Num(), 20))
	{
		return false;
	}

	int32 OutOfOrder = 0;
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		if (All[Index - 1].EntryId >= All[Index].EntryId)
		{
			++OutOfOrder;
		}
	}
	TestEqual(TEXT("reader rows are strictly ascending by EntryId"), OutOfOrder, 0);
	TestEqual(TEXT("first reader row is EntryId 1"), All[0].EntryId, 1);
	TestEqual(TEXT("last reader row is EntryId 20"), All[19].EntryId, 20);

	struct FAnchor
	{
		int32 EntryId;
		const TCHAR* Expected[94];
	};
	const TArray<FAnchor> Anchors = {
		{ 1, { TEXT("1"), TEXT("\ube0c\ub860\uc988"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("150"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("100"), TEXT("50"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("180000"), TEXT("2820000"), TEXT("10000"), TEXT("150"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("200"), TEXT("60"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("200000"), TEXT("2790000"), TEXT("10000"), TEXT("150"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("300"), TEXT("80"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("220000"), TEXT("2760000"), TEXT("10000") } },
		{ 2, { TEXT("2"), TEXT("\uc2e4\ubc84"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("160"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("5"), TEXT("5"),
			TEXT("5"), TEXT("5"), TEXT("250"), TEXT("120"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("210000"), TEXT("3000000"), TEXT("9000"), TEXT("160"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("6"), TEXT("6"),
			TEXT("6"), TEXT("6"), TEXT("360"), TEXT("150"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("235000"), TEXT("2970000"), TEXT("9000"), TEXT("160"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("7"), TEXT("7"),
			TEXT("7"), TEXT("7"), TEXT("470"), TEXT("180"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("260000"), TEXT("2880000"), TEXT("9000") } },
		{ 4, { TEXT("4"), TEXT("\ud06c\ub9ac\uc2a4\ud0c8"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("180"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("16"), TEXT("16"),
			TEXT("16"), TEXT("16"), TEXT("750"), TEXT("400"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("320000"), TEXT("3280000"), TEXT("7000"), TEXT("180"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("18"), TEXT("18"),
			TEXT("18"), TEXT("18"), TEXT("950"), TEXT("500"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("350000"), TEXT("3240000"), TEXT("7000") } },
		{ 13, { TEXT("13"), TEXT("\ub808\ub4dc"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("220"), TEXT("140"),
			TEXT("140"), TEXT("140"), TEXT("1"), TEXT("310"), TEXT("0"), TEXT("7"),
			TEXT("0"), TEXT("0"), TEXT("250"), TEXT("150"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("70"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("195000"), TEXT("3000000"), TEXT("9000"), TEXT("220"), TEXT("140"),
			TEXT("140"), TEXT("140"), TEXT("1"), TEXT("310"), TEXT("0"), TEXT("8"),
			TEXT("0"), TEXT("0"), TEXT("350"), TEXT("200"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("80"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("230000"), TEXT("2980000"), TEXT("8000"), TEXT("220"), TEXT("140"),
			TEXT("140"), TEXT("140"), TEXT("1"), TEXT("310"), TEXT("0"), TEXT("9"),
			TEXT("0"), TEXT("0"), TEXT("700"), TEXT("320"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("90"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("265000"), TEXT("2960000"), TEXT("7000") } },
		{ 20, { TEXT("20"), TEXT("\uac00\uc774\uc544"), TEXT("titan_b.chx"), TEXT("t_bone_h01_lod2.mod"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("190"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("32"), TEXT("0"), TEXT("2000"), TEXT("400"), TEXT("800"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("360000"), TEXT("3360000"), TEXT("8000"), TEXT("190"), TEXT("100"),
			TEXT("100"), TEXT("100"), TEXT("1"), TEXT("300"), TEXT("0"), TEXT("0"),
			TEXT("35"), TEXT("0"), TEXT("2500"), TEXT("470"), TEXT("1000"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"), TEXT("0"),
			TEXT("0"), TEXT("400000"), TEXT("3300000"), TEXT("7000") } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJTitanListDef* Found = LXJTitanLists::FindByEntryId(Anchor.EntryId);
		if (!TestNotNull(*FString::Printf(TEXT("EntryId %d exists"), Anchor.EntryId), Found))
		{
			continue;
		}
		TArray<FString> Actual;
		LXJTitanListTest::FlattenDef(*Found, Actual);
		const FString Tag = FString::Printf(TEXT("EntryId %d"), Anchor.EntryId);
		for (int32 Index = 0; Index < 94; ++Index)
		{
			TestEqual(*FString::Printf(TEXT("%s token[%d]"), *Tag, Index),
				Actual[Index], FString(Anchor.Expected[Index]));
		}
	}

	int32 Unfindable = 0;
	for (const FLXJTitanListDef& Def : All)
	{
		const FLXJTitanListDef* Found = LXJTitanLists::FindByEntryId(Def.EntryId);
		TArray<FString> Left;
		TArray<FString> Right;
		if (Found)
		{
			LXJTitanListTest::FlattenDef(*Found, Left);
		}
		LXJTitanListTest::FlattenDef(Def, Right);
		if (!Found || Left != Right)
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindByEntryId finds every catalog row"), Unfindable, 0);

	TestNull(TEXT("EntryId 0 is not a row"), LXJTitanLists::FindByEntryId(0));
	TestNull(TEXT("EntryId 21 is not a row"), LXJTitanLists::FindByEntryId(21));
	TestNull(TEXT("EntryId -1 is not a row"), LXJTitanLists::FindByEntryId(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
