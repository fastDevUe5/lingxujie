#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJItemRareOptionInfo.h"
#include "LXJItemRareOptionInfoTable.h"
#include "Engine/DataTable.h"

// LXJ-615: the imported DataTable asset is the contract: the 14 client Item_RareOptionInfo.bin
// '#KIND' rows (39 tab columns: Kind, Section and 19 Min/Max integer pairs), stored literally
// with the leading '#'.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemRareOptionInfoTableTest, "LingXuJie.ItemRareOptionInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemRareOptionInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_ItemRareOptionInfo.DT_ItemRareOptionInfo"));
	if (!TestNotNull(TEXT("item rare option table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 14 client Item_RareOptionInfo.bin rows are present"), Table->GetRowMap().Num(), 14);

	// Kind, Section, then the 38 literal integers in column order (19 Min/Max pairs).
	struct FAnchor
	{
		const TCHAR* RowName;
		const TCHAR* Kind;
		const TCHAR* Section;
		int32 Values[38];
	};
	const FAnchor Anchors[] = {
		{ TEXT("GUM"), TEXT("#GUM"), TEXT("@WEAPONS"),
		  { 0, 0, 0, 0, 0, 0, 0, 0, 50, 375, 25, 188, 60, 450, 10, 150,
		    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("AMGI"), TEXT("#AMGI"), TEXT("@WEAPONS"),
		  { 0, 0, 0, 0, 0, 0, 0, 0, 50, 375, 25, 188, 60, 450, 10, 150,
		    0, 0, 15, 225, 15, 225, 15, 225, 15, 225, 15, 225, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("DRESS"), TEXT("#DRESS"), TEXT("@PROTECTOR"),
		  { 0, 0, 0, 0, 0, 0, 0, 0, 100, 2500, 50, 1250, 120, 3000, 0, 0,
		    20, 375, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 200, 3750, 200, 3750, 200, 3750, 200, 3750, 200, 3750 } },
		{ TEXT("RING"), TEXT("#RING"), TEXT("@ACCESSARY"),
		  { 5, 75, 5, 75, 5, 75, 5, 75, 0, 0, 0, 0, 0, 0, 0, 0,
		    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
		{ TEXT("BELT"), TEXT("#BELT"), TEXT("@ACCESSARY"),
		  { 2, 25, 2, 25, 2, 25, 2, 25, 150, 6250, 75, 3125, 180, 7500, 0, 0,
		    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 } },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJItemRareOptionInfoRow* Row = Table->FindRow<FLXJItemRareOptionInfoRow>(FName(Anchor.RowName), TEXT("ItemRareOptionInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s Kind"), *Tag), Row->Kind, FString(Anchor.Kind));
		TestEqual(*FString::Printf(TEXT("%s Section"), *Tag), Row->Section, FString(Anchor.Section));
		const int32 Actual[38] = {
			Row->GENGOL_Min, Row->GENGOL_Max, Row->MINCHUB_Min, Row->MINCHUB_Max,
			Row->CHERYUK_Min, Row->CHERYUK_Max, Row->SIMMEK_Min, Row->SIMMEK_Max,
			Row->LIFE_Min, Row->LIFE_Max, Row->NAERYUK_Min, Row->NAERYUK_Max,
			Row->SHIELD_Min, Row->SHIELD_Max, Row->PHYATT_Min, Row->PHYATT_Max,
			Row->PHYDEF_Min, Row->PHYDEF_Max, Row->FIRE_AT_Min, Row->FIRE_AT_Max,
			Row->EARTH_AT_Min, Row->EARTH_AT_Max, Row->IRON_AT_Min, Row->IRON_AT_Max,
			Row->WATER_AT_Min, Row->WATER_AT_Max, Row->TREE_AT_Min, Row->TREE_AT_Max,
			Row->FIRE_DF_Min, Row->FIRE_DF_Max, Row->EATRH_DF_Min, Row->EATRH_DF_Max,
			Row->IRON_DF_Min, Row->IRON_DF_Max, Row->WATER_DF_Min, Row->WATER_DF_Max,
			Row->TREE_DF_Min, Row->TREE_DF_Max,
		};
		for (int32 Index = 0; Index < 38; ++Index)
		{
			TestEqual(*FString::Printf(TEXT("%s value column %d"), *Tag, Index), Actual[Index], Anchor.Values[Index]);
		}
	}
	TSet<FString> Kinds;
	int32 WeaponRows = 0;
	int32 ProtectorRows = 0;
	int32 AccessaryRows = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJItemRareOptionInfoRow* Row = Table->FindRow<FLXJItemRareOptionInfoRow>(Pair.Key, TEXT("ItemRareOptionInfoTableTest"), false);
		if (Row && Row->Kind.Len() > 0)
		{
			TestEqual(*FString::Printf(TEXT("row %s name is the kind without '#'"), *Pair.Key.ToString()),
				Pair.Key.ToString(), Row->Kind.RightChop(1));
			Kinds.Add(Row->Kind);
			WeaponRows += Row->Section == TEXT("@WEAPONS") ? 1 : 0;
			ProtectorRows += Row->Section == TEXT("@PROTECTOR") ? 1 : 0;
			AccessaryRows += Row->Section == TEXT("@ACCESSARY") ? 1 : 0;
		}
	}
	TestEqual(TEXT("all 14 kinds are distinct"), Kinds.Num(), 14);
	TestEqual(TEXT("@WEAPONS groups 6 kinds"), WeaponRows, 6);
	TestEqual(TEXT("@PROTECTOR groups 3 kinds"), ProtectorRows, 3);
	TestEqual(TEXT("@ACCESSARY groups 5 kinds"), AccessaryRows, 5);
	return true;
}

// LXJ-615: the C++ reader is filled from DT_ItemRareOptionInfo, sorts kinds by name, accepts
// kind names with or without '#', resolves the 19 literal stat tokens and falls back to defaults.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemRareOptionInfoReaderTest, "LingXuJie.ItemRareOptionInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemRareOptionInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FString>& StatNames = LXJItemRareOptionInfo::StatNames();
	TestEqual(TEXT("19 literal stat tokens"), StatNames.Num(), 19);
	if (StatNames.Num() == 19)
	{
		TestEqual(TEXT("stat 0 is GENGOL"), StatNames[0], FString(TEXT("GENGOL")));
		TestEqual(TEXT("stat 15 keeps the client spelling EATRH_DF"), StatNames[15], FString(TEXT("EATRH_DF")));
		TestEqual(TEXT("stat 18 is TREE_DF"), StatNames[18], FString(TEXT("TREE_DF")));
	}

	TestEqual(TEXT("reader exposes all 14 rows"), LXJItemRareOptionInfo::All().Num(), 14);
	if (LXJItemRareOptionInfo::All().Num() == 14)
	{
		TestEqual(TEXT("row 0 is sorted first by kind name"), LXJItemRareOptionInfo::All()[0].Kind, FString(TEXT("#AMGI")));
		TestEqual(TEXT("row 0 section"), LXJItemRareOptionInfo::All()[0].Section, FString(TEXT("@WEAPONS")));
		TestEqual(TEXT("row 0 holds 38 values"), LXJItemRareOptionInfo::All()[0].Values.Num(), 38);
		TestEqual(TEXT("last row is sorted last by kind name"), LXJItemRareOptionInfo::All()[13].Kind, FString(TEXT("#SHOES")));
		TestEqual(TEXT("last row section"), LXJItemRareOptionInfo::All()[13].Section, FString(TEXT("@PROTECTOR")));
	}

	const FLXJItemRareOptionInfoDef* ByHash = LXJItemRareOptionInfo::FindKind(TEXT("#GUM"));
	const FLXJItemRareOptionInfoDef* WithoutHash = LXJItemRareOptionInfo::FindKind(TEXT("GUM"));
	const FLXJItemRareOptionInfoDef* Lower = LXJItemRareOptionInfo::FindKind(TEXT("gum"));
	if (TestNotNull(TEXT("#GUM exists"), ByHash))
	{
		TestEqual(TEXT("GUM section"), ByHash->Section, FString(TEXT("@WEAPONS")));
		TestTrue(TEXT("kind lookup ignores a missing '#'"), WithoutHash == ByHash);
		TestTrue(TEXT("kind lookup ignores case"), Lower == ByHash);
	}

	const FLXJItemRareOptionInfoDef* Belt = LXJItemRareOptionInfo::FindKind(TEXT("#BELT"));
	if (TestNotNull(TEXT("#BELT exists"), Belt))
	{
		int32 Min = 0;
		int32 Max = 0;
		TestTrue(TEXT("BELT LIFE stat resolves"), LXJItemRareOptionInfo::FindStat(*Belt, TEXT("life"), Min, Max));
		TestEqual(TEXT("BELT LIFE Min"), Min, 150);
		TestEqual(TEXT("BELT LIFE Max"), Max, 6250);
		TestTrue(TEXT("BELT SHIELD stat resolves"), LXJItemRareOptionInfo::FindStat(*Belt, TEXT("SHIELD"), Min, Max));
		TestEqual(TEXT("BELT SHIELD Min"), Min, 180);
		TestEqual(TEXT("BELT SHIELD Max"), Max, 7500);
	}

	const FLXJItemRareOptionInfoDef* Amgi = LXJItemRareOptionInfo::FindKind(TEXT("AMGI"));
	if (TestNotNull(TEXT("AMGI exists"), Amgi))
	{
		int32 Min = 0;
		int32 Max = 0;
		TestTrue(TEXT("AMGI FIRE_AT resolves"), LXJItemRareOptionInfo::FindStat(*Amgi, TEXT("FIRE_AT"), Min, Max));
		TestEqual(TEXT("AMGI FIRE_AT Min"), Min, 15);
		TestEqual(TEXT("AMGI FIRE_AT Max"), Max, 225);
		TestTrue(TEXT("AMGI GENGOL resolves"), LXJItemRareOptionInfo::FindStat(*Amgi, TEXT("GENGOL"), Min, Max));
		TestEqual(TEXT("AMGI GENGOL Min"), Min, 0);
		TestEqual(TEXT("AMGI GENGOL Max"), Max, 0);
	}

	const FLXJItemRareOptionInfoDef* Dress = LXJItemRareOptionInfo::FindKind(TEXT("#DRESS"));
	if (TestNotNull(TEXT("#DRESS exists"), Dress))
	{
		int32 Min = 0;
		int32 Max = 0;
		TestTrue(TEXT("DRESS EATRH_DF resolves"), LXJItemRareOptionInfo::FindStat(*Dress, TEXT("eatrh_df"), Min, Max));
		TestEqual(TEXT("DRESS EATRH_DF Min"), Min, 200);
		TestEqual(TEXT("DRESS EATRH_DF Max"), Max, 3750);
		TestFalse(TEXT("EARTH_DF is not accepted: the client spelling is kept"), LXJItemRareOptionInfo::FindStat(*Dress, TEXT("EARTH_DF"), Min, Max));
		TestTrue(TEXT("DRESS PHYDEF resolves"), LXJItemRareOptionInfo::FindStat(*Dress, TEXT("PHYDEF"), Min, Max));
		TestEqual(TEXT("DRESS PHYDEF Min"), Min, 20);
		TestEqual(TEXT("DRESS PHYDEF Max"), Max, 375);
	}

	if (ByHash)
	{
		int32 Min = 0;
		int32 Max = 0;
		TestFalse(TEXT("unknown stat is not found"), LXJItemRareOptionInfo::FindStat(*ByHash, TEXT("NOPE"), Min, Max));
		TestEqual(TEXT("GetMin returns the literal value"), LXJItemRareOptionInfo::GetMin(TEXT("GUM"), TEXT("SHIELD"), 0), 60);
		TestEqual(TEXT("GetMax returns the literal value"), LXJItemRareOptionInfo::GetMax(TEXT("GUM"), TEXT("SHIELD"), 0), 450);
	}
	TestEqual(TEXT("GetMin returns the default for an unknown kind"), LXJItemRareOptionInfo::GetMin(TEXT("NO_SUCH_KIND"), TEXT("LIFE"), -7), -7);
	TestEqual(TEXT("GetMax returns the default for an unknown stat"), LXJItemRareOptionInfo::GetMax(TEXT("BELT"), TEXT("NOPE"), -7), -7);
	TestEqual(TEXT("GetMax reads the literal Max token"), LXJItemRareOptionInfo::GetMax(TEXT("BELT"), TEXT("LIFE"), -7), 6250);
	TestEqual(TEXT("GetMin reads the literal zero"), LXJItemRareOptionInfo::GetMin(TEXT("#belt"), TEXT("tree_df"), -7), 0);
	TestNull(TEXT("unknown kind is not found"), LXJItemRareOptionInfo::FindKind(TEXT("NOPE")));
	TestNull(TEXT("empty kind is not found"), LXJItemRareOptionInfo::FindKind(TEXT("")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
