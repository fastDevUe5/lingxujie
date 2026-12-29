#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJPlusItemEffect.h"
#include "LXJPlusItemEffectTable.h"
#include "LXJAvatarItemException.h"
#include "LXJAvatarItemExceptionTable.h"
#include "LXJSMonsterList.h"
#include "LXJSMonsterListTable.h"
#include "Engine/DataTable.h"

// LXJ-650: the imported DataTable assets are the contract.
// PlusItemEffect.bin: 6 records (ItemType 1..6) x 20 .chx name tokens.
// AvatarItemException.bin: 20 source lines, client first-row-wins => 19 effective rows
//   (source line 20 (53226, 1) is dropped, 53226 -> 0 from source line 9).
// SMonsterList.bin: declared count 2, rows (EntryIndex, LeadingValue, FileName).
// Row names are decimal ItemType / decimal ItemIndex / decimal 0-based EntryIndex.
// Column names are candidate labels, not interpreted.

namespace
{
	const TCHAR* Lxj650PlusWeapon(int32 ItemType)
	{
		switch (ItemType)
		{
		case 1: return TEXT("gum");
		case 2: return TEXT("kwon");
		case 3: return TEXT("do");
		case 4: return TEXT("chang");
		case 5: return TEXT("gung");
		case 6: return TEXT("amki");
		default: return nullptr;
		}
	}

	FString Lxj650PlusName(const TCHAR* Weapon, const TCHAR* Gender, const TCHAR* Grade)
	{
		return FString::Printf(TEXT("%s_%s%s.chx"), Gender, Weapon, Grade);
	}

	bool Lxj650ExpectedPlusNames(int32 ItemType, TArray<FString>& Out)
	{
		Out.Reset();
		const TCHAR* Weapon = Lxj650PlusWeapon(ItemType);
		if (!Weapon)
		{
			return false;
		}
		const TCHAR* Grades[3] = { TEXT("+10"), TEXT("+13"), TEXT("+16") };
		const int32 Repeats[3] = { 3, 3, 4 };
		for (int32 GradeIndex = 0; GradeIndex < 3; ++GradeIndex)
		{
			for (int32 Repeat = 0; Repeat < Repeats[GradeIndex]; ++Repeat)
			{
				Out.Add(Lxj650PlusName(Weapon, TEXT("m"), Grades[GradeIndex]));
				Out.Add(Lxj650PlusName(Weapon, TEXT("w"), Grades[GradeIndex]));
			}
		}
		return Out.Num() == 20;
	}

	// 19 effective rows of AvatarItemException in source order.
	const int32 Lxj650AvatarExpected[19][2] = {
		{ 53001, 0 }, { 53002, 0 }, { 53003, 1 }, { 53006, 1 }, { 53009, 1 },
		{ 53012, 1 }, { 53015, 1 }, { 53225, 0 }, { 53226, 0 }, { 53235, 0 },
		{ 53236, 0 }, { 53244, 1 }, { 53247, 1 }, { 53250, 1 }, { 53253, 1 },
		{ 53256, 1 }, { 57695, 1 }, { 57696, 1 }, { 57697, 1 },
	};
}

// LXJ-650: PlusItemEffect table -> DT_PlusItemEffect (6 rows x 20 name tokens).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ650PlusItemEffectTableTest,
	"LingXuJie.PlusItemEffect.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ650PlusItemEffectTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_PlusItemEffect.DT_PlusItemEffect"));
	if (!TestNotNull(TEXT("plus item effect table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 6 client PlusItemEffect records are present"),
		Table->GetRowMap().Num(), 6);

	for (int32 ItemType = 1; ItemType <= 6; ++ItemType)
	{
		const FString RowName = FString::FromInt(ItemType);
		const FLXJPlusItemEffectRow* Row = Table->FindRow<FLXJPlusItemEffectRow>(
			FName(*RowName), TEXT("LXJ650PlusItemEffectTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), ItemType), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d ItemType"), ItemType), Row->ItemType, ItemType);
		TArray<FString> Actual;
		Actual.Add(Row->ChxName1);
		Actual.Add(Row->ChxName2);
		Actual.Add(Row->ChxName3);
		Actual.Add(Row->ChxName4);
		Actual.Add(Row->ChxName5);
		Actual.Add(Row->ChxName6);
		Actual.Add(Row->ChxName7);
		Actual.Add(Row->ChxName8);
		Actual.Add(Row->ChxName9);
		Actual.Add(Row->ChxName10);
		Actual.Add(Row->ChxName11);
		Actual.Add(Row->ChxName12);
		Actual.Add(Row->ChxName13);
		Actual.Add(Row->ChxName14);
		Actual.Add(Row->ChxName15);
		Actual.Add(Row->ChxName16);
		Actual.Add(Row->ChxName17);
		Actual.Add(Row->ChxName18);
		Actual.Add(Row->ChxName19);
		Actual.Add(Row->ChxName20);
		TArray<FString> Expected;
		const bool bBuilt = Lxj650ExpectedPlusNames(ItemType, Expected);
		TestTrue(*FString::Printf(TEXT("row %d expected names built"), ItemType), bBuilt);
		if (TestEqual(*FString::Printf(TEXT("row %d ChxName count"), ItemType),
			Actual.Num(), Expected.Num()))
		{
			for (int32 NameIndex = 0; NameIndex < Expected.Num(); ++NameIndex)
			{
				TestTrue(*FString::Printf(TEXT("row %d ChxName%d verbatim"),
					ItemType, NameIndex + 1),
					Actual[NameIndex].Equals(Expected[NameIndex], ESearchCase::CaseSensitive));
			}
		}
	}
	TestNull(TEXT("row 0 is absent"), Table->FindRow<FLXJPlusItemEffectRow>(
		FName(TEXT("0")), TEXT("LXJ650PlusItemEffectTableTest"), false));
	TestNull(TEXT("row 7 is absent"), Table->FindRow<FLXJPlusItemEffectRow>(
		FName(TEXT("7")), TEXT("LXJ650PlusItemEffectTableTest"), false));
	TestNull(TEXT("non-numeric row name is absent"), Table->FindRow<FLXJPlusItemEffectRow>(
		FName(TEXT("abc")), TEXT("LXJ650PlusItemEffectTableTest"), false));
	return true;
}

// LXJ-650: the PlusItemEffect reader returns the same contract in ascending ItemType order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ650PlusItemEffectReaderTest,
	"LingXuJie.PlusItemEffect.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ650PlusItemEffectReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJPlusItemEffectDef>& All = LXJPlusItemEffects::All();
	if (!TestEqual(TEXT("reader returns all 6 client records"), All.Num(), 6))
	{
		return false;
	}
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		const int32 ItemType = Index + 1;
		TestEqual(*FString::Printf(TEXT("row %d ItemType"), ItemType),
			All[Index].ItemType, ItemType);
		TArray<FString> Expected;
		const bool bBuilt = Lxj650ExpectedPlusNames(ItemType, Expected);
		if (!TestTrue(*FString::Printf(TEXT("row %d expected names built"), ItemType), bBuilt))
		{
			continue;
		}
		if (!TestEqual(*FString::Printf(TEXT("row %d ChxNames count"), ItemType),
			All[Index].ChxNames.Num(), Expected.Num()))
		{
			continue;
		}
		for (int32 NameIndex = 0; NameIndex < Expected.Num(); ++NameIndex)
		{
			TestTrue(*FString::Printf(TEXT("row %d ChxNames[%d] verbatim"),
				ItemType, NameIndex),
				All[Index].ChxNames[NameIndex].Equals(Expected[NameIndex],
					ESearchCase::CaseSensitive));
		}
		const FLXJPlusItemEffectDef* Found = LXJPlusItemEffects::FindByItemType(ItemType);
		if (TestNotNull(*FString::Printf(TEXT("FindByItemType(%d)"), ItemType), Found))
		{
			TestEqual(*FString::Printf(TEXT("FindByItemType(%d) ItemType"), ItemType),
				Found->ItemType, ItemType);
			TestEqual(*FString::Printf(TEXT("FindByItemType(%d) ChxNames count"), ItemType),
				Found->ChxNames.Num(), 20);
		}
	}
	TestNull(TEXT("ItemType 0 is not a row"), LXJPlusItemEffects::FindByItemType(0));
	TestNull(TEXT("ItemType 7 is not a row"), LXJPlusItemEffects::FindByItemType(7));
	return true;
}

// LXJ-650: AvatarItemException table -> DT_AvatarItemException (19 effective rows).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ650AvatarItemExceptionTableTest,
	"LingXuJie.AvatarItemException.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ650AvatarItemExceptionTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_AvatarItemException.DT_AvatarItemException"));
	if (!TestNotNull(TEXT("avatar item exception table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("19 effective client AvatarItemException rows are present"),
		Table->GetRowMap().Num(), 19);

	int32 Kind0 = 0;
	for (int32 Index = 0; Index < 19; ++Index)
	{
		const int32 ItemIndex = Lxj650AvatarExpected[Index][0];
		const int32 Kind = Lxj650AvatarExpected[Index][1];
		const FString RowName = FString::FromInt(ItemIndex);
		const FLXJAvatarItemExceptionRow* Row = Table->FindRow<FLXJAvatarItemExceptionRow>(
			FName(*RowName), TEXT("LXJ650AvatarItemExceptionTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), ItemIndex), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d ItemIndex"), ItemIndex), Row->ItemIndex, ItemIndex);
		TestEqual(*FString::Printf(TEXT("row %d Kind"), ItemIndex), Row->Kind, Kind);
		if (Row->Kind == 0)
		{
			++Kind0;
		}
	}
	TestEqual(TEXT("Kind 0 rows equal 6"), Kind0, 6);
	const FLXJAvatarItemExceptionRow* Duplicate = Table->FindRow<FLXJAvatarItemExceptionRow>(
		FName(TEXT("53226")), TEXT("LXJ650AvatarItemExceptionTableTest"), false);
	if (TestNotNull(TEXT("row 53226 exists (first row wins)"), Duplicate))
	{
		TestEqual(TEXT("row 53226 keeps the first Kind 0, not the dropped line 20 Kind 1"),
			Duplicate->Kind, 0);
	}
	TestNull(TEXT("row 53000 is absent"), Table->FindRow<FLXJAvatarItemExceptionRow>(
		FName(TEXT("53000")), TEXT("LXJ650AvatarItemExceptionTableTest"), false));
	TestNull(TEXT("row 53227 is absent"), Table->FindRow<FLXJAvatarItemExceptionRow>(
		FName(TEXT("53227")), TEXT("LXJ650AvatarItemExceptionTableTest"), false));
	TestNull(TEXT("non-numeric row name is absent"), Table->FindRow<FLXJAvatarItemExceptionRow>(
		FName(TEXT("abc")), TEXT("LXJ650AvatarItemExceptionTableTest"), false));
	return true;
}

// LXJ-650: the AvatarItemException reader returns the same 19 effective rows.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ650AvatarItemExceptionReaderTest,
	"LingXuJie.AvatarItemException.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ650AvatarItemExceptionReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJAvatarItemExceptionDef>& All = LXJAvatarItemExceptions::All();
	if (!TestEqual(TEXT("reader returns all 19 effective client rows"), All.Num(), 19))
	{
		return false;
	}
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		const int32 ItemIndex = Lxj650AvatarExpected[Index][0];
		const int32 Kind = Lxj650AvatarExpected[Index][1];
		TestEqual(*FString::Printf(TEXT("row %d ItemIndex"), Index),
			All[Index].ItemIndex, ItemIndex);
		TestEqual(*FString::Printf(TEXT("row %d Kind"), Index), All[Index].Kind, Kind);
		const FLXJAvatarItemExceptionDef* Found =
			LXJAvatarItemExceptions::FindByItemIndex(ItemIndex);
		if (TestNotNull(*FString::Printf(TEXT("FindByItemIndex(%d)"), ItemIndex), Found))
		{
			TestEqual(*FString::Printf(TEXT("FindByItemIndex(%d) ItemIndex"), ItemIndex),
				Found->ItemIndex, ItemIndex);
			TestEqual(*FString::Printf(TEXT("FindByItemIndex(%d) Kind"), ItemIndex),
				Found->Kind, Kind);
		}
	}
	const FLXJAvatarItemExceptionDef* Duplicate =
		LXJAvatarItemExceptions::FindByItemIndex(53226);
	if (TestNotNull(TEXT("FindByItemIndex(53226)"), Duplicate))
	{
		TestEqual(TEXT("FindByItemIndex(53226) keeps Kind 0"), Duplicate->Kind, 0);
	}
	TestNull(TEXT("ItemIndex 53000 is not a row"),
		LXJAvatarItemExceptions::FindByItemIndex(53000));
	TestNull(TEXT("ItemIndex 53227 is not a row"),
		LXJAvatarItemExceptions::FindByItemIndex(53227));
	TestNull(TEXT("ItemIndex -1 is not a row"),
		LXJAvatarItemExceptions::FindByItemIndex(-1));
	return true;
}

// LXJ-650: SMonsterList table -> DT_SMonsterList (2 rows).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ650SMonsterListTableTest,
	"LingXuJie.SMonsterList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ650SMonsterListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_SMonsterList.DT_SMonsterList"));
	if (!TestNotNull(TEXT("smonster list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 2 client SMonsterList rows are present"),
		Table->GetRowMap().Num(), 2);
	const TCHAR* const ExpectedNames[2] = { TEXT("sBoss001.bin"), TEXT("sBoss002.bin") };
	for (int32 EntryIndex = 0; EntryIndex < 2; ++EntryIndex)
	{
		const FString RowName = FString::FromInt(EntryIndex);
		const FLXJSMonsterListRow* Row = Table->FindRow<FLXJSMonsterListRow>(
			FName(*RowName), TEXT("LXJ650SMonsterListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), EntryIndex), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d EntryIndex"), EntryIndex),
			Row->EntryIndex, EntryIndex);
		TestEqual(*FString::Printf(TEXT("row %d LeadingValue"), EntryIndex),
			Row->LeadingValue, EntryIndex);
		TestTrue(*FString::Printf(TEXT("row %d FileName verbatim '%s'"),
			EntryIndex, ExpectedNames[EntryIndex]),
			Row->FileName.Equals(FString(ExpectedNames[EntryIndex]), ESearchCase::CaseSensitive));
	}
	TestNull(TEXT("row 2 is absent"), Table->FindRow<FLXJSMonsterListRow>(
		FName(TEXT("2")), TEXT("LXJ650SMonsterListTableTest"), false));
	TestNull(TEXT("non-numeric row name is absent"), Table->FindRow<FLXJSMonsterListRow>(
		FName(TEXT("abc")), TEXT("LXJ650SMonsterListTableTest"), false));
	return true;
}

// LXJ-650: the SMonsterList reader returns the same 2 rows in ascending EntryIndex order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ650SMonsterListReaderTest,
	"LingXuJie.SMonsterList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ650SMonsterListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJSMonsterListDef>& All = LXJSMonsterLists::All();
	if (!TestEqual(TEXT("reader returns all 2 client rows"), All.Num(), 2))
	{
		return false;
	}
	const TCHAR* const ExpectedNames[2] = { TEXT("sBoss001.bin"), TEXT("sBoss002.bin") };
	for (int32 EntryIndex = 0; EntryIndex < All.Num(); ++EntryIndex)
	{
		TestEqual(*FString::Printf(TEXT("row %d EntryIndex"), EntryIndex),
			All[EntryIndex].EntryIndex, EntryIndex);
		TestEqual(*FString::Printf(TEXT("row %d LeadingValue"), EntryIndex),
			All[EntryIndex].LeadingValue, EntryIndex);
		TestTrue(*FString::Printf(TEXT("row %d FileName verbatim '%s'"),
			EntryIndex, ExpectedNames[EntryIndex]),
			All[EntryIndex].FileName.Equals(FString(ExpectedNames[EntryIndex]),
				ESearchCase::CaseSensitive));
		const FLXJSMonsterListDef* Found = LXJSMonsterLists::FindByEntryIndex(EntryIndex);
		if (TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%d)"), EntryIndex), Found))
		{
			TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%d) EntryIndex"), EntryIndex),
				Found->EntryIndex, EntryIndex);
			TestTrue(*FString::Printf(TEXT("FindByEntryIndex(%d) FileName"), EntryIndex),
				Found->FileName.Equals(All[EntryIndex].FileName, ESearchCase::CaseSensitive));
		}
	}
	TestNull(TEXT("EntryIndex -1 is not a row"), LXJSMonsterLists::FindByEntryIndex(-1));
	TestNull(TEXT("EntryIndex 2 is not a row"), LXJSMonsterLists::FindByEntryIndex(2));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
