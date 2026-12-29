#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJCharMakeSelectOption.h"
#include "LXJCharMakeSelectOptionTable.h"
#include "LXJSkinSelectItemList.h"
#include "LXJSkinSelectItemListTable.h"
#include "Engine/DataTable.h"

// LXJ-651: the imported DataTable assets are the contract.
// CharMake_SelectOption.bin: 8 option categories x (OptionCount, 8 (Name, Value1, Value2)
//   slots; unused slots are "" and 0). Row name = OptionKey (e.g. CMID_SexType).
// SkinSelectItemList.bin: 24 rows (Index 1..24) x (SkinName, LimitLevel, EquipItem1..3).
//   Row name = decimal Index.
// Column names are candidate labels, not interpreted.

namespace
{
	struct Lxj651CharMakeSlot
	{
		const TCHAR* Name;
		int32 Value1;
		int32 Value2;
	};

	struct Lxj651CharMakeAnchor
	{
		const TCHAR* Key;
		int32 Count;
		Lxj651CharMakeSlot Slots[8];
	};

	const Lxj651CharMakeAnchor Lxj651CharMakeAnchors[] = {
		{ TEXT("CMID_SexType"), 2, {
			{ TEXT("侠士"), 0, 0 }, { TEXT("侠女"), 1, 0 }, { TEXT(""), 0, 0 }, { TEXT(""), 0, 0 },
			{ TEXT(""), 0, 0 }, { TEXT(""), 0, 0 }, { TEXT(""), 0, 0 }, { TEXT(""), 0, 0 } } },
		{ TEXT("CMID_WeaponType"), 6, {
			{ TEXT("剑"), 12050, 2 }, { TEXT("拳"), 14050, 4 }, { TEXT("刀"), 16050, 3 },
			{ TEXT("枪"), 18050, 5 }, { TEXT("弓"), 20050, 6 }, { TEXT("暗器"), 22050, 7 },
			{ TEXT(""), 0, 0 }, { TEXT(""), 0, 0 } } },
		{ TEXT("CMID_ClothType"), 1, {
			{ TEXT("轻罗衣"), 24250, 0 }, { TEXT(""), 0, 0 }, { TEXT(""), 0, 0 }, { TEXT(""), 0, 0 },
			{ TEXT(""), 0, 0 }, { TEXT(""), 0, 0 }, { TEXT(""), 0, 0 }, { TEXT(""), 0, 0 } } },
	};

	struct Lxj651SkinAnchor
	{
		int32 Index;
		const TCHAR* SkinName;
		int32 LimitLevel;
		int32 EquipItem1;
		int32 EquipItem2;
		int32 EquipItem3;
	};

	const Lxj651SkinAnchor Lxj651SkinAnchors[] = {
		{ 1, TEXT("무명복^s스킨^s세트"), 1, 25000, 23000, 27000 },
		{ 13, TEXT("현철갑^s스킨^s세트"), 26, 25120, 23120, 27120 },
		{ 24, TEXT("권왕갑^s스킨^s세트"), 66, 25230, 23230, 27230 },
	};
}

// LXJ-651: CharMake_SelectOption table -> DT_CharMakeSelectOption (8 rows x 27 CSV columns).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ651CharMakeSelectOptionTableTest,
	"LingXuJie.CharMakeSelectOption.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ651CharMakeSelectOptionTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_CharMakeSelectOption.DT_CharMakeSelectOption"));
	if (!TestNotNull(TEXT("char make select option table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 8 client CharMake_SelectOption rows are present"),
		Table->GetRowMap().Num(), 8);

	for (const Lxj651CharMakeAnchor& Anchor : Lxj651CharMakeAnchors)
	{
		const FLXJCharMakeSelectOptionRow* Row = Table->FindRow<FLXJCharMakeSelectOptionRow>(
			FName(Anchor.Key), TEXT("LXJ651CharMakeSelectOptionTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.Key), Row))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("row %s OptionKey verbatim"), Anchor.Key),
			Row->OptionKey.Equals(FString(Anchor.Key), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("row %s OptionCount"), Anchor.Key),
			Row->OptionCount, Anchor.Count);
		const FString ActualNames[8] = {
			Row->Option1Name, Row->Option2Name, Row->Option3Name, Row->Option4Name,
			Row->Option5Name, Row->Option6Name, Row->Option7Name, Row->Option8Name };
		const int32 ActualValue1[8] = {
			Row->Option1Value1, Row->Option2Value1, Row->Option3Value1, Row->Option4Value1,
			Row->Option5Value1, Row->Option6Value1, Row->Option7Value1, Row->Option8Value1 };
		const int32 ActualValue2[8] = {
			Row->Option1Value2, Row->Option2Value2, Row->Option3Value2, Row->Option4Value2,
			Row->Option5Value2, Row->Option6Value2, Row->Option7Value2, Row->Option8Value2 };
		for (int32 Slot = 0; Slot < 8; ++Slot)
		{
			TestTrue(*FString::Printf(TEXT("row %s slot %d name verbatim"), Anchor.Key, Slot + 1),
				ActualNames[Slot].Equals(FString(Anchor.Slots[Slot].Name),
					ESearchCase::CaseSensitive));
			TestEqual(*FString::Printf(TEXT("row %s slot %d Value1"), Anchor.Key, Slot + 1),
				ActualValue1[Slot], Anchor.Slots[Slot].Value1);
			TestEqual(*FString::Printf(TEXT("row %s slot %d Value2"), Anchor.Key, Slot + 1),
				ActualValue2[Slot], Anchor.Slots[Slot].Value2);
		}
	}
	TestNull(TEXT("row CMID_Unknown is absent"), Table->FindRow<FLXJCharMakeSelectOptionRow>(
		FName(TEXT("CMID_Unknown")), TEXT("LXJ651CharMakeSelectOptionTableTest"), false));
	return true;
}

// LXJ-651: the CharMake_SelectOption reader returns the same 8 rows.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ651CharMakeSelectOptionReaderTest,
	"LingXuJie.CharMakeSelectOption.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ651CharMakeSelectOptionReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJCharMakeSelectOptionDef>& All = LXJCharMakeSelectOptions::All();
	if (!TestEqual(TEXT("reader returns all 8 client rows"), All.Num(), 8))
	{
		return false;
	}
	int32 TotalOptions = 0;
	for (const FLXJCharMakeSelectOptionDef& Def : All)
	{
		if (!TestEqual(*FString::Printf(TEXT("%s has 8 slot entries"), *Def.OptionKey),
			Def.OptionNames.Num(), 8))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("%s OptionValue1 count"), *Def.OptionKey),
			Def.OptionValue1.Num(), 8);
		TestEqual(*FString::Printf(TEXT("%s OptionValue2 count"), *Def.OptionKey),
			Def.OptionValue2.Num(), 8);
		TotalOptions += Def.OptionCount;
		const FLXJCharMakeSelectOptionDef* Found = LXJCharMakeSelectOptions::FindByOptionKey(Def.OptionKey);
		if (TestNotNull(*FString::Printf(TEXT("FindByOptionKey(%s)"), *Def.OptionKey), Found))
		{
			TestEqual(*FString::Printf(TEXT("FindByOptionKey(%s) OptionCount"), *Def.OptionKey),
				Found->OptionCount, Def.OptionCount);
		}
	}
	TestEqual(TEXT("declared option counts sum to 42"), TotalOptions, 42);

	for (const Lxj651CharMakeAnchor& Anchor : Lxj651CharMakeAnchors)
	{
		const FLXJCharMakeSelectOptionDef* Found =
			LXJCharMakeSelectOptions::FindByOptionKey(FString(Anchor.Key));
		if (!TestNotNull(*FString::Printf(TEXT("FindByOptionKey(%s)"), Anchor.Key), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByOptionKey(%s) OptionCount"), Anchor.Key),
			Found->OptionCount, Anchor.Count);
		if (!TestEqual(*FString::Printf(TEXT("FindByOptionKey(%s) slot count"), Anchor.Key),
			Found->OptionNames.Num(), 8))
		{
			continue;
		}
		for (int32 Slot = 0; Slot < 8; ++Slot)
		{
			TestTrue(*FString::Printf(TEXT("FindByOptionKey(%s) slot %d name verbatim"),
				Anchor.Key, Slot + 1),
				Found->OptionNames[Slot].Equals(FString(Anchor.Slots[Slot].Name),
					ESearchCase::CaseSensitive));
			TestEqual(*FString::Printf(TEXT("FindByOptionKey(%s) slot %d Value1"),
				Anchor.Key, Slot + 1), Found->OptionValue1[Slot], Anchor.Slots[Slot].Value1);
			TestEqual(*FString::Printf(TEXT("FindByOptionKey(%s) slot %d Value2"),
				Anchor.Key, Slot + 1), Found->OptionValue2[Slot], Anchor.Slots[Slot].Value2);
		}
	}
	// The reader lookup must not fold case the way UDataTable::FindRow does.
	TestTrue(TEXT("OptionKey lookup is case-sensitive"),
		LXJCharMakeSelectOptions::FindByOptionKey(FString(TEXT("CMID_SexType"))) != nullptr);
	TestNull(TEXT("lower-case option key is not found"),
		LXJCharMakeSelectOptions::FindByOptionKey(FString(TEXT("cmid_sextype"))));
	TestNull(TEXT("unknown option key is not found"),
		LXJCharMakeSelectOptions::FindByOptionKey(FString(TEXT("CMID_Unknown"))));
	return true;
}

// LXJ-651: SkinSelectItemList table -> DT_SkinSelectItemList (24 rows x 7 CSV columns).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ651SkinSelectItemListTableTest,
	"LingXuJie.SkinSelectItemList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ651SkinSelectItemListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_SkinSelectItemList.DT_SkinSelectItemList"));
	if (!TestNotNull(TEXT("skin select item list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 24 client SkinSelectItemList rows are present"),
		Table->GetRowMap().Num(), 24);

	for (const Lxj651SkinAnchor& Anchor : Lxj651SkinAnchors)
	{
		const FString RowName = FString::FromInt(Anchor.Index);
		const FLXJSkinSelectItemListRow* Row = Table->FindRow<FLXJSkinSelectItemListRow>(
			FName(*RowName), TEXT("LXJ651SkinSelectItemListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.Index), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d Index"), Anchor.Index), Row->Index, Anchor.Index);
		TestTrue(*FString::Printf(TEXT("row %d SkinName verbatim"), Anchor.Index),
			Row->SkinName.Equals(FString(Anchor.SkinName), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("row %d LimitLevel"), Anchor.Index),
			Row->LimitLevel, Anchor.LimitLevel);
		TestEqual(*FString::Printf(TEXT("row %d EquipItem1"), Anchor.Index),
			Row->EquipItem1, Anchor.EquipItem1);
		TestEqual(*FString::Printf(TEXT("row %d EquipItem2"), Anchor.Index),
			Row->EquipItem2, Anchor.EquipItem2);
		TestEqual(*FString::Printf(TEXT("row %d EquipItem3"), Anchor.Index),
			Row->EquipItem3, Anchor.EquipItem3);
	}
	TestNull(TEXT("row 0 is absent"), Table->FindRow<FLXJSkinSelectItemListRow>(
		FName(TEXT("0")), TEXT("LXJ651SkinSelectItemListTableTest"), false));
	TestNull(TEXT("row 25 is absent"), Table->FindRow<FLXJSkinSelectItemListRow>(
		FName(TEXT("25")), TEXT("LXJ651SkinSelectItemListTableTest"), false));
	return true;
}

// LXJ-651: the SkinSelectItemList reader returns the same 24 rows in ascending Index order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ651SkinSelectItemListReaderTest,
	"LingXuJie.SkinSelectItemList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ651SkinSelectItemListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJSkinSelectItemListDef>& All = LXJSkinSelectItemLists::All();
	if (!TestEqual(TEXT("reader returns all 24 client rows"), All.Num(), 24))
	{
		return false;
	}
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		const int32 ExpectedIndex = Index + 1;
		TestEqual(*FString::Printf(TEXT("row %d Index"), Index),
			All[Index].Index, ExpectedIndex);
		const FLXJSkinSelectItemListDef* Found = LXJSkinSelectItemLists::FindByIndex(ExpectedIndex);
		if (TestNotNull(*FString::Printf(TEXT("FindByIndex(%d)"), ExpectedIndex), Found))
		{
			TestEqual(*FString::Printf(TEXT("FindByIndex(%d) Index"), ExpectedIndex),
				Found->Index, ExpectedIndex);
			TestTrue(*FString::Printf(TEXT("FindByIndex(%d) SkinName matches All"), ExpectedIndex),
				Found->SkinName.Equals(All[Index].SkinName, ESearchCase::CaseSensitive));
		}
	}
	for (const Lxj651SkinAnchor& Anchor : Lxj651SkinAnchors)
	{
		const FLXJSkinSelectItemListDef* Found =
			LXJSkinSelectItemLists::FindByIndex(Anchor.Index);
		if (!TestNotNull(*FString::Printf(TEXT("FindByIndex(%d)"), Anchor.Index), Found))
		{
			continue;
		}
		TestTrue(*FString::Printf(TEXT("FindByIndex(%d) SkinName verbatim"), Anchor.Index),
			Found->SkinName.Equals(FString(Anchor.SkinName), ESearchCase::CaseSensitive));
		TestEqual(*FString::Printf(TEXT("FindByIndex(%d) LimitLevel"), Anchor.Index),
			Found->LimitLevel, Anchor.LimitLevel);
		TestEqual(*FString::Printf(TEXT("FindByIndex(%d) EquipItem1"), Anchor.Index),
			Found->EquipItem1, Anchor.EquipItem1);
		TestEqual(*FString::Printf(TEXT("FindByIndex(%d) EquipItem2"), Anchor.Index),
			Found->EquipItem2, Anchor.EquipItem2);
		TestEqual(*FString::Printf(TEXT("FindByIndex(%d) EquipItem3"), Anchor.Index),
			Found->EquipItem3, Anchor.EquipItem3);
	}
	TestNull(TEXT("Index 0 is not a row"), LXJSkinSelectItemLists::FindByIndex(0));
	TestNull(TEXT("Index 25 is not a row"), LXJSkinSelectItemLists::FindByIndex(25));
	TestNull(TEXT("Index -1 is not a row"), LXJSkinSelectItemLists::FindByIndex(-1));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
