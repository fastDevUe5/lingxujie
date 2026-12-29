#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJItemMixList.h"
#include "LXJItemMixListTable.h"
#include "Engine/DataTable.h"

// LXJ-644: the imported DataTable asset is the contract: the 65312 data rows of
// Resource/ItemMixList.bin (28 tab tokens per line, no header/comment/blank line). Row
// name = decimal EntryId = 1-based source line ordinal 1..65312. Column names are candidate
// labels, not interpreted.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemMixListTableTest,
	"LingXuJie.ItemMixList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemMixListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_ItemMixList.DT_ItemMixList"));
	if (!TestNotNull(TEXT("item mix list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 65312 ItemMixList.bin data rows are present"),
		Table->GetRowMap().Num(), 65312);

	// Every EntryId 1..65312 is present as an exact decimal row name.
	int32 MissingRows = 0;
	for (int32 EntryId = 1; EntryId <= 65312; ++EntryId)
	{
		const FString RowName = FString::FromInt(EntryId);
		const FLXJItemMixListRow* Row = Table->FindRow<FLXJItemMixListRow>(
			FName(*RowName), TEXT("ItemMixListTableTest"), false);
		if (!Row || Row->EntryId != EntryId)
		{
			++MissingRows;
		}
	}
	TestEqual(TEXT("decimal row names 1..65312 all exist and match EntryId"), MissingRows, 0);

	// Anchor rows: complete source-row values from item_mix_list_schema.json.
	{
		const FString RowName = FString::FromInt(1);
		const FLXJItemMixListRow* Row = Table->FindRow<FLXJItemMixListRow>(
			FName(*RowName), TEXT("ItemMixListTableTest"), false);
		if (TestNotNull(TEXT("row 1 exists"), Row))
		{
			TestEqual(TEXT("row 1 EntryId"), Row->EntryId, 1);
			TestEqual(TEXT("row 1 BaseItemId"), Row->BaseItemId, 11000);
			TestEqual(TEXT("row 1 Flag1"), Row->Flag1, 1);
			TestEqual(TEXT("row 1 BaseItemName"), Row->BaseItemName, TEXT("목검"));
			TestEqual(TEXT("row 1 BaseCount"), Row->BaseCount, 4);
			TestEqual(TEXT("row 1 ResultItemId"), Row->ResultItemId, 11001);
			TestEqual(TEXT("row 1 ResultItemName"), Row->ResultItemName, TEXT("목검+1"));
			TestEqual(TEXT("row 1 ResultCount"), Row->ResultCount, 1);
			TestEqual(TEXT("row 1 Value7"), Row->Value7, 227);
			TestEqual(TEXT("row 1 Value8"), Row->Value8, 10000);
			TestEqual(TEXT("row 1 MaterialCount"), Row->MaterialCount, 2);
			TestEqual(TEXT("row 1 Material1Id"), Row->Material1Id, 11000);
			TestEqual(TEXT("row 1 Material1Name"), Row->Material1Name, TEXT("목검"));
			TestEqual(TEXT("row 1 Material1Qty"), Row->Material1Qty, 1);
			TestEqual(TEXT("row 1 Material2Id"), Row->Material2Id, 50200);
			TestEqual(TEXT("row 1 Material2Name"), Row->Material2Name, TEXT("강철"));
			TestEqual(TEXT("row 1 Material2Qty"), Row->Material2Qty, 1);
			TestEqual(TEXT("row 1 Material3Id"), Row->Material3Id, 0);
			TestEqual(TEXT("row 1 Material3Name"), Row->Material3Name, TEXT(""));
			TestEqual(TEXT("row 1 Material3Qty"), Row->Material3Qty, 0);
			TestEqual(TEXT("row 1 Material4Id"), Row->Material4Id, 0);
			TestEqual(TEXT("row 1 Material4Name"), Row->Material4Name, TEXT(""));
			TestEqual(TEXT("row 1 Material4Qty"), Row->Material4Qty, 0);
			TestEqual(TEXT("row 1 Material5Id"), Row->Material5Id, 0);
			TestEqual(TEXT("row 1 Material5Name"), Row->Material5Name, TEXT(""));
			TestEqual(TEXT("row 1 Material5Qty"), Row->Material5Qty, 0);
			TestEqual(TEXT("row 1 Material6Id"), Row->Material6Id, 0);
			TestEqual(TEXT("row 1 Material6Name"), Row->Material6Name, TEXT(""));
			TestEqual(TEXT("row 1 Material6Qty"), Row->Material6Qty, 0);
		}
	}
	{
		const FString RowName = FString::FromInt(11884);
		const FLXJItemMixListRow* Row = Table->FindRow<FLXJItemMixListRow>(
			FName(*RowName), TEXT("ItemMixListTableTest"), false);
		if (TestNotNull(TEXT("row 11884 exists"), Row))
		{
			TestEqual(TEXT("row 11884 EntryId"), Row->EntryId, 11884);
			TestEqual(TEXT("row 11884 BaseItemId"), Row->BaseItemId, 51500);
			TestEqual(TEXT("row 11884 Flag1"), Row->Flag1, 0);
			TestEqual(TEXT("row 11884 BaseItemName"), Row->BaseItemName, TEXT("원석"));
			TestEqual(TEXT("row 11884 BaseCount"), Row->BaseCount, 2);
			TestEqual(TEXT("row 11884 ResultItemId"), Row->ResultItemId, 51501);
			TestEqual(TEXT("row 11884 ResultItemName"), Row->ResultItemName, TEXT("원석+1"));
			TestEqual(TEXT("row 11884 ResultCount"), Row->ResultCount, 1);
			TestEqual(TEXT("row 11884 Value7"), Row->Value7, 200000);
			TestEqual(TEXT("row 11884 Value8"), Row->Value8, 10000);
			TestEqual(TEXT("row 11884 MaterialCount"), Row->MaterialCount, 1);
			TestEqual(TEXT("row 11884 Material1Id"), Row->Material1Id, 51500);
			TestEqual(TEXT("row 11884 Material1Name"), Row->Material1Name, TEXT("원석"));
			TestEqual(TEXT("row 11884 Material1Qty"), Row->Material1Qty, 1);
			TestEqual(TEXT("row 11884 Material2Id"), Row->Material2Id, 0);
			TestEqual(TEXT("row 11884 Material2Name"), Row->Material2Name, TEXT(""));
			TestEqual(TEXT("row 11884 Material2Qty"), Row->Material2Qty, 0);
			TestEqual(TEXT("row 11884 Material3Id"), Row->Material3Id, 0);
			TestEqual(TEXT("row 11884 Material3Name"), Row->Material3Name, TEXT(""));
			TestEqual(TEXT("row 11884 Material3Qty"), Row->Material3Qty, 0);
			TestEqual(TEXT("row 11884 Material4Id"), Row->Material4Id, 0);
			TestEqual(TEXT("row 11884 Material4Name"), Row->Material4Name, TEXT(""));
			TestEqual(TEXT("row 11884 Material4Qty"), Row->Material4Qty, 0);
			TestEqual(TEXT("row 11884 Material5Id"), Row->Material5Id, 0);
			TestEqual(TEXT("row 11884 Material5Name"), Row->Material5Name, TEXT(""));
			TestEqual(TEXT("row 11884 Material5Qty"), Row->Material5Qty, 0);
			TestEqual(TEXT("row 11884 Material6Id"), Row->Material6Id, 0);
			TestEqual(TEXT("row 11884 Material6Name"), Row->Material6Name, TEXT(""));
			TestEqual(TEXT("row 11884 Material6Qty"), Row->Material6Qty, 0);
		}
	}
	{
		const FString RowName = FString::FromInt(63430);
		const FLXJItemMixListRow* Row = Table->FindRow<FLXJItemMixListRow>(
			FName(*RowName), TEXT("ItemMixListTableTest"), false);
		if (TestNotNull(TEXT("row 63430 exists"), Row))
		{
			TestEqual(TEXT("row 63430 EntryId"), Row->EntryId, 63430);
			TestEqual(TEXT("row 63430 BaseItemId"), Row->BaseItemId, 8211);
			TestEqual(TEXT("row 63430 Flag1"), Row->Flag1, 0);
			TestEqual(TEXT("row 63430 BaseItemName"), Row->BaseItemName, TEXT("붉은호박"));
			TestEqual(TEXT("row 63430 BaseCount"), Row->BaseCount, 2);
			TestEqual(TEXT("row 63430 ResultItemId"), Row->ResultItemId, 51120);
			TestEqual(TEXT("row 63430 ResultItemName"), Row->ResultItemName, TEXT("검은호박(1시간)"));
			TestEqual(TEXT("row 63430 ResultCount"), Row->ResultCount, 1);
			TestEqual(TEXT("row 63430 Value7"), Row->Value7, 500000);
			TestEqual(TEXT("row 63430 Value8"), Row->Value8, 10000);
			TestEqual(TEXT("row 63430 MaterialCount"), Row->MaterialCount, 4);
			TestEqual(TEXT("row 63430 Material1Id"), Row->Material1Id, 8212);
			TestEqual(TEXT("row 63430 Material1Name"), Row->Material1Name, TEXT("파란호박"));
			TestEqual(TEXT("row 63430 Material1Qty"), Row->Material1Qty, 1);
			TestEqual(TEXT("row 63430 Material2Id"), Row->Material2Id, 8213);
			TestEqual(TEXT("row 63430 Material2Name"), Row->Material2Name, TEXT("노란호박"));
			TestEqual(TEXT("row 63430 Material2Qty"), Row->Material2Qty, 1);
			TestEqual(TEXT("row 63430 Material3Id"), Row->Material3Id, 50404);
			TestEqual(TEXT("row 63430 Material3Name"), Row->Material3Name, TEXT("소금"));
			TestEqual(TEXT("row 63430 Material3Qty"), Row->Material3Qty, 8);
			TestEqual(TEXT("row 63430 Material4Id"), Row->Material4Id, 50402);
			TestEqual(TEXT("row 63430 Material4Name"), Row->Material4Name, TEXT("차"));
			TestEqual(TEXT("row 63430 Material4Qty"), Row->Material4Qty, 1);
			TestEqual(TEXT("row 63430 Material5Id"), Row->Material5Id, 0);
			TestEqual(TEXT("row 63430 Material5Name"), Row->Material5Name, TEXT(""));
			TestEqual(TEXT("row 63430 Material5Qty"), Row->Material5Qty, 0);
			TestEqual(TEXT("row 63430 Material6Id"), Row->Material6Id, 0);
			TestEqual(TEXT("row 63430 Material6Name"), Row->Material6Name, TEXT(""));
			TestEqual(TEXT("row 63430 Material6Qty"), Row->Material6Qty, 0);
		}
	}
	{
		const FString RowName = FString::FromInt(63466);
		const FLXJItemMixListRow* Row = Table->FindRow<FLXJItemMixListRow>(
			FName(*RowName), TEXT("ItemMixListTableTest"), false);
		if (TestNotNull(TEXT("row 63466 exists"), Row))
		{
			TestEqual(TEXT("row 63466 EntryId"), Row->EntryId, 63466);
			TestEqual(TEXT("row 63466 BaseItemId"), Row->BaseItemId, 51165);
			TestEqual(TEXT("row 63466 Flag1"), Row->Flag1, 0);
			TestEqual(TEXT("row 63466 BaseItemName"), Row->BaseItemName, TEXT("길(吉)"));
			TestEqual(TEXT("row 63466 BaseCount"), Row->BaseCount, 4);
			TestEqual(TEXT("row 63466 ResultItemId"), Row->ResultItemId, 51174);
			TestEqual(TEXT("row 63466 ResultItemName"), Row->ResultItemName, TEXT("은^s원숭이"));
			TestEqual(TEXT("row 63466 ResultCount"), Row->ResultCount, 1);
			TestEqual(TEXT("row 63466 Value7"), Row->Value7, 88888);
			TestEqual(TEXT("row 63466 Value8"), Row->Value8, 10000);
			TestEqual(TEXT("row 63466 MaterialCount"), Row->MaterialCount, 6);
			TestEqual(TEXT("row 63466 Material1Id"), Row->Material1Id, 51166);
			TestEqual(TEXT("row 63466 Material1Name"), Row->Material1Name, TEXT("상(祥)"));
			TestEqual(TEXT("row 63466 Material1Qty"), Row->Material1Qty, 1);
			TestEqual(TEXT("row 63466 Material2Id"), Row->Material2Id, 51167);
			TestEqual(TEXT("row 63466 Material2Name"), Row->Material2Name, TEXT("여(如)"));
			TestEqual(TEXT("row 63466 Material2Qty"), Row->Material2Qty, 1);
			TestEqual(TEXT("row 63466 Material3Id"), Row->Material3Id, 51168);
			TestEqual(TEXT("row 63466 Material3Name"), Row->Material3Name, TEXT("의(意)"));
			TestEqual(TEXT("row 63466 Material3Qty"), Row->Material3Qty, 1);
			TestEqual(TEXT("row 63466 Material4Id"), Row->Material4Id, 51169);
			TestEqual(TEXT("row 63466 Material4Name"), Row->Material4Name, TEXT("하(賀)"));
			TestEqual(TEXT("row 63466 Material4Qty"), Row->Material4Qty, 1);
			TestEqual(TEXT("row 63466 Material5Id"), Row->Material5Id, 51170);
			TestEqual(TEXT("row 63466 Material5Name"), Row->Material5Name, TEXT("신(新)"));
			TestEqual(TEXT("row 63466 Material5Qty"), Row->Material5Qty, 1);
			TestEqual(TEXT("row 63466 Material6Id"), Row->Material6Id, 51171);
			TestEqual(TEXT("row 63466 Material6Name"), Row->Material6Name, TEXT("년(年)"));
			TestEqual(TEXT("row 63466 Material6Qty"), Row->Material6Qty, 1);
		}
	}
	{
		const FString RowName = FString::FromInt(65312);
		const FLXJItemMixListRow* Row = Table->FindRow<FLXJItemMixListRow>(
			FName(*RowName), TEXT("ItemMixListTableTest"), false);
		if (TestNotNull(TEXT("row 65312 exists"), Row))
		{
			TestEqual(TEXT("row 65312 EntryId"), Row->EntryId, 65312);
			TestEqual(TEXT("row 65312 BaseItemId"), Row->BaseItemId, 54031);
			TestEqual(TEXT("row 65312 Flag1"), Row->Flag1, 1);
			TestEqual(TEXT("row 65312 BaseItemName"), Row->BaseItemName, TEXT("백호환^s주문서"));
			TestEqual(TEXT("row 65312 BaseCount"), Row->BaseCount, 1);
			TestEqual(TEXT("row 65312 ResultItemId"), Row->ResultItemId, 33400);
			TestEqual(TEXT("row 65312 ResultItemName"), Row->ResultItemName, TEXT("백호환"));
			TestEqual(TEXT("row 65312 ResultCount"), Row->ResultCount, 1);
			TestEqual(TEXT("row 65312 Value7"), Row->Value7, 1);
			TestEqual(TEXT("row 65312 Value8"), Row->Value8, 10000);
			TestEqual(TEXT("row 65312 MaterialCount"), Row->MaterialCount, 6);
			TestEqual(TEXT("row 65312 Material1Id"), Row->Material1Id, 50105);
			TestEqual(TEXT("row 65312 Material1Name"), Row->Material1Name, TEXT("백호피"));
			TestEqual(TEXT("row 65312 Material1Qty"), Row->Material1Qty, 10);
			TestEqual(TEXT("row 65312 Material2Id"), Row->Material2Id, 54006);
			TestEqual(TEXT("row 65312 Material2Name"), Row->Material2Name, TEXT("주술사의기록^s태"));
			TestEqual(TEXT("row 65312 Material2Qty"), Row->Material2Qty, 25);
			TestEqual(TEXT("row 65312 Material3Id"), Row->Material3Id, 54002);
			TestEqual(TEXT("row 65312 Material3Name"), Row->Material3Name, TEXT("주술사의기록^s곤"));
			TestEqual(TEXT("row 65312 Material3Qty"), Row->Material3Qty, 20);
			TestEqual(TEXT("row 65312 Material4Id"), Row->Material4Id, 54016);
			TestEqual(TEXT("row 65312 Material4Name"), Row->Material4Name, TEXT("기록의조각^s진"));
			TestEqual(TEXT("row 65312 Material4Qty"), Row->Material4Qty, 17);
			TestEqual(TEXT("row 65312 Material5Id"), Row->Material5Id, 54013);
			TestEqual(TEXT("row 65312 Material5Name"), Row->Material5Name, TEXT("기록의조각^s손"));
			TestEqual(TEXT("row 65312 Material5Qty"), Row->Material5Qty, 14);
			TestEqual(TEXT("row 65312 Material6Id"), Row->Material6Id, 54014);
			TestEqual(TEXT("row 65312 Material6Name"), Row->Material6Name, TEXT("기록의조각^s태"));
			TestEqual(TEXT("row 65312 Material6Qty"), Row->Material6Qty, 16);
		}
	}

	// Whole-table invariants measured from the source file (schema stats).
	TSet<int32> BaseIds;
	TSet<int32> ResultIds;
	TSet<FString> BaseNames;
	TSet<FString> ResultNames;
	TSet<int32> Value7s;
	TSet<int32> Flag1s;
	TSet<int32> Value8s;
	TSet<int32> SlotIds[6];
	TSet<FString> SlotNames[6];
	TSet<int32> SlotQtys[6];
	TSet<int32> MaterialIds;
	TMap<int32, int32> BaseCounts;
	TMap<int32, int32> ResultCounts;
	TMap<int32, int32> MaterialCounts;
	TMap<int32, int32> Flag1Counts;
	TMap<int32, int32> Value8Counts;
	TMap<FString, int32> TokenSignatures;
	int32 BadSlotCounts = 0;
	int32 BadEmptyTriples = 0;
	int32 NonEmptySlots[6] = { 0, 0, 0, 0, 0, 0 };
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJItemMixListRow* Row = Table->FindRow<FLXJItemMixListRow>(Pair.Key,
			TEXT("ItemMixListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		BaseIds.Add(Row->BaseItemId);
		ResultIds.Add(Row->ResultItemId);
		BaseNames.Add(Row->BaseItemName);
		ResultNames.Add(Row->ResultItemName);
		Value7s.Add(Row->Value7);
		Flag1s.Add(Row->Flag1);
		Value8s.Add(Row->Value8);
		BaseCounts.FindOrAdd(Row->BaseCount)++;
		ResultCounts.FindOrAdd(Row->ResultCount)++;
		MaterialCounts.FindOrAdd(Row->MaterialCount)++;
		Flag1Counts.FindOrAdd(Row->Flag1)++;
		Value8Counts.FindOrAdd(Row->Value8)++;
		int32 RowNonEmpty = 0;
		if (Row->Material1Id != 0 || !Row->Material1Name.IsEmpty() || Row->Material1Qty != 0)
		{
			++RowNonEmpty;
			++NonEmptySlots[0];
			SlotIds[0].Add(Row->Material1Id);
			SlotNames[0].Add(Row->Material1Name);
			SlotQtys[0].Add(Row->Material1Qty);
			MaterialIds.Add(Row->Material1Id);
		}
		if ((Row->Material1Id == 0) != Row->Material1Name.IsEmpty() || (Row->Material1Id == 0) != (Row->Material1Qty == 0))
		{
			++BadEmptyTriples;
		}
		if (Row->Material2Id != 0 || !Row->Material2Name.IsEmpty() || Row->Material2Qty != 0)
		{
			++RowNonEmpty;
			++NonEmptySlots[1];
			SlotIds[1].Add(Row->Material2Id);
			SlotNames[1].Add(Row->Material2Name);
			SlotQtys[1].Add(Row->Material2Qty);
			MaterialIds.Add(Row->Material2Id);
		}
		if ((Row->Material2Id == 0) != Row->Material2Name.IsEmpty() || (Row->Material2Id == 0) != (Row->Material2Qty == 0))
		{
			++BadEmptyTriples;
		}
		if (Row->Material3Id != 0 || !Row->Material3Name.IsEmpty() || Row->Material3Qty != 0)
		{
			++RowNonEmpty;
			++NonEmptySlots[2];
			SlotIds[2].Add(Row->Material3Id);
			SlotNames[2].Add(Row->Material3Name);
			SlotQtys[2].Add(Row->Material3Qty);
			MaterialIds.Add(Row->Material3Id);
		}
		if ((Row->Material3Id == 0) != Row->Material3Name.IsEmpty() || (Row->Material3Id == 0) != (Row->Material3Qty == 0))
		{
			++BadEmptyTriples;
		}
		if (Row->Material4Id != 0 || !Row->Material4Name.IsEmpty() || Row->Material4Qty != 0)
		{
			++RowNonEmpty;
			++NonEmptySlots[3];
			SlotIds[3].Add(Row->Material4Id);
			SlotNames[3].Add(Row->Material4Name);
			SlotQtys[3].Add(Row->Material4Qty);
			MaterialIds.Add(Row->Material4Id);
		}
		if ((Row->Material4Id == 0) != Row->Material4Name.IsEmpty() || (Row->Material4Id == 0) != (Row->Material4Qty == 0))
		{
			++BadEmptyTriples;
		}
		if (Row->Material5Id != 0 || !Row->Material5Name.IsEmpty() || Row->Material5Qty != 0)
		{
			++RowNonEmpty;
			++NonEmptySlots[4];
			SlotIds[4].Add(Row->Material5Id);
			SlotNames[4].Add(Row->Material5Name);
			SlotQtys[4].Add(Row->Material5Qty);
			MaterialIds.Add(Row->Material5Id);
		}
		if ((Row->Material5Id == 0) != Row->Material5Name.IsEmpty() || (Row->Material5Id == 0) != (Row->Material5Qty == 0))
		{
			++BadEmptyTriples;
		}
		if (Row->Material6Id != 0 || !Row->Material6Name.IsEmpty() || Row->Material6Qty != 0)
		{
			++RowNonEmpty;
			++NonEmptySlots[5];
			SlotIds[5].Add(Row->Material6Id);
			SlotNames[5].Add(Row->Material6Name);
			SlotQtys[5].Add(Row->Material6Qty);
			MaterialIds.Add(Row->Material6Id);
		}
		if ((Row->Material6Id == 0) != Row->Material6Name.IsEmpty() || (Row->Material6Id == 0) != (Row->Material6Qty == 0))
		{
			++BadEmptyTriples;
		}
		if (RowNonEmpty != Row->MaterialCount)
		{
			++BadSlotCounts;
		}
		const FString Signature = FString::Printf(TEXT("%d|%d|%d|%s|%d|%d|%s|%d|%d|%d|%d|%d|%s|%d|%d|%s|%d|%d|%s|%d|%d|%s|%d|%d|%s|%d|%d|%s|%d"),
			Row->EntryId, Row->BaseItemId, Row->Flag1, *Row->BaseItemName, Row->BaseCount, Row->ResultItemId, *Row->ResultItemName, Row->ResultCount, Row->Value7, Row->Value8, Row->MaterialCount, Row->Material1Id, *Row->Material1Name, Row->Material1Qty, Row->Material2Id, *Row->Material2Name, Row->Material2Qty, Row->Material3Id, *Row->Material3Name, Row->Material3Qty, Row->Material4Id, *Row->Material4Name, Row->Material4Qty, Row->Material5Id, *Row->Material5Name, Row->Material5Qty, Row->Material6Id, *Row->Material6Name, Row->Material6Qty);
		TokenSignatures.FindOrAdd(Signature)++;
	}
	TestEqual(TEXT("distinct BaseItemId"), BaseIds.Num(), 13752);
	TestEqual(TEXT("distinct BaseItemName"), BaseNames.Num(), 13744);
	TestEqual(TEXT("distinct ResultItemId"), ResultIds.Num(), 13455);
	TestEqual(TEXT("distinct ResultItemName"), ResultNames.Num(), 13451);
	TestEqual(TEXT("distinct Value7"), Value7s.Num(), 624);
	TestEqual(TEXT("distinct Value8"), Value8s.Num(), 6);
	TestEqual(TEXT("distinct Flag1"), Flag1s.Num(), 2);
	TestEqual(TEXT("distinct BaseCount"), BaseCounts.Num(), 14);
	TestEqual(TEXT("distinct ResultCount"), ResultCounts.Num(), 2);
	TestEqual(TEXT("distinct MaterialCount"), MaterialCounts.Num(), 6);
	TestEqual(TEXT("distinct material ids across the 6 slots"), MaterialIds.Num(), 11760);
	TestEqual(TEXT("BaseCount 1 rows"), BaseCounts.FindRef(1), 1080);
	TestEqual(TEXT("BaseCount 2 rows"), BaseCounts.FindRef(2), 954);
	TestEqual(TEXT("BaseCount 3 rows"), BaseCounts.FindRef(3), 2640);
	TestEqual(TEXT("BaseCount 4 rows"), BaseCounts.FindRef(4), 12544);
	TestEqual(TEXT("BaseCount 5 rows"), BaseCounts.FindRef(5), 14440);
	TestEqual(TEXT("BaseCount 6 rows"), BaseCounts.FindRef(6), 24120);
	TestEqual(TEXT("BaseCount 7 rows"), BaseCounts.FindRef(7), 7504);
	TestEqual(TEXT("BaseCount 8 rows"), BaseCounts.FindRef(8), 224);
	TestEqual(TEXT("BaseCount 9 rows"), BaseCounts.FindRef(9), 45);
	TestEqual(TEXT("BaseCount 10 rows"), BaseCounts.FindRef(10), 1310);
	TestEqual(TEXT("BaseCount 11 rows"), BaseCounts.FindRef(11), 11);
	TestEqual(TEXT("BaseCount 12 rows"), BaseCounts.FindRef(12), 84);
	TestEqual(TEXT("BaseCount 13 rows"), BaseCounts.FindRef(13), 338);
	TestEqual(TEXT("BaseCount 18 rows"), BaseCounts.FindRef(18), 18);
	TestEqual(TEXT("ResultCount 1 rows"), ResultCounts.FindRef(1), 53406);
	TestEqual(TEXT("ResultCount 2 rows"), ResultCounts.FindRef(2), 11906);
	TestEqual(TEXT("MaterialCount 0 rows"), MaterialCounts.FindRef(0), 904);
	TestEqual(TEXT("MaterialCount 1 rows"), MaterialCounts.FindRef(1), 51860);
	TestEqual(TEXT("MaterialCount 2 rows"), MaterialCounts.FindRef(2), 12227);
	TestEqual(TEXT("MaterialCount 3 rows"), MaterialCounts.FindRef(3), 268);
	TestEqual(TEXT("MaterialCount 4 rows"), MaterialCounts.FindRef(4), 36);
	TestEqual(TEXT("MaterialCount 6 rows"), MaterialCounts.FindRef(6), 17);
	TestEqual(TEXT("Flag1 0 rows"), Flag1Counts.FindRef(0), 1127);
	TestEqual(TEXT("Flag1 1 rows"), Flag1Counts.FindRef(1), 64185);
	TestEqual(TEXT("Value8 5000 rows"), Value8Counts.FindRef(5000), 23856);
	TestEqual(TEXT("Value8 6000 rows"), Value8Counts.FindRef(6000), 50);
	TestEqual(TEXT("Value8 7000 rows"), Value8Counts.FindRef(7000), 340);
	TestEqual(TEXT("Value8 8000 rows"), Value8Counts.FindRef(8000), 260);
	TestEqual(TEXT("Value8 9000 rows"), Value8Counts.FindRef(9000), 20);
	TestEqual(TEXT("Value8 10000 rows"), Value8Counts.FindRef(10000), 40786);
	TestEqual(TEXT("BadSlotCounts"), BadSlotCounts, 0);
	TestEqual(TEXT("BadEmptyTriples"), BadEmptyTriples, 0);
	TestEqual(TEXT("Material1 non-empty rows"), NonEmptySlots[0], 64408);
	TestEqual(TEXT("distinct Material1 id"), SlotIds[0].Num(), 11693);
	TestEqual(TEXT("distinct Material1 name"), SlotNames[0].Num(), 11692);
	TestEqual(TEXT("distinct Material1 qty"), SlotQtys[0].Num(), 38);
	TestEqual(TEXT("Material2 non-empty rows"), NonEmptySlots[1], 12548);
	TestEqual(TEXT("distinct Material2 id"), SlotIds[1].Num(), 80);
	TestEqual(TEXT("distinct Material2 name"), SlotNames[1].Num(), 80);
	TestEqual(TEXT("distinct Material2 qty"), SlotQtys[1].Num(), 31);
	TestEqual(TEXT("Material3 non-empty rows"), NonEmptySlots[2], 321);
	TestEqual(TEXT("distinct Material3 id"), SlotIds[2].Num(), 31);
	TestEqual(TEXT("distinct Material3 name"), SlotNames[2].Num(), 31);
	TestEqual(TEXT("distinct Material3 qty"), SlotQtys[2].Num(), 29);
	TestEqual(TEXT("Material4 non-empty rows"), NonEmptySlots[3], 53);
	TestEqual(TEXT("distinct Material4 id"), SlotIds[3].Num(), 17);
	TestEqual(TEXT("distinct Material4 name"), SlotNames[3].Num(), 17);
	TestEqual(TEXT("distinct Material4 qty"), SlotQtys[3].Num(), 15);
	TestEqual(TEXT("Material5 non-empty rows"), NonEmptySlots[4], 17);
	TestEqual(TEXT("distinct Material5 id"), SlotIds[4].Num(), 8);
	TestEqual(TEXT("distinct Material5 name"), SlotNames[4].Num(), 8);
	TestEqual(TEXT("distinct Material5 qty"), SlotQtys[4].Num(), 9);
	TestEqual(TEXT("Material6 non-empty rows"), NonEmptySlots[5], 17);
	TestEqual(TEXT("distinct Material6 id"), SlotIds[5].Num(), 5);
	TestEqual(TEXT("distinct Material6 name"), SlotNames[5].Num(), 5);
	TestEqual(TEXT("distinct Material6 qty"), SlotQtys[5].Num(), 9);
	int32 DuplicateGroups = 0;
	int32 DuplicateRows = 0;
	for (const TPair<FString, int32>& Pair : TokenSignatures)
	{
		if (Pair.Value > 1)
		{
			++DuplicateGroups;
			DuplicateRows += Pair.Value;
		}
	}
	TestEqual(TEXT("exact duplicate row groups"), DuplicateGroups, 0);
	TestEqual(TEXT("rows in exact duplicate row groups"), DuplicateRows, 0);
	TestEqual(TEXT("entry 0 is not a row"),
		Table->FindRow<FLXJItemMixListRow>(FName(TEXT("0")), TEXT("ItemMixListTableTest"),
			false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("entry 65313 is not a row"),
		Table->FindRow<FLXJItemMixListRow>(FName(TEXT("65313")), TEXT("ItemMixListTableTest"),
			false) != nullptr ? 1 : 0, 0);
	return true;
}

// LXJ-644: the read-only reader returns the same contract in EntryId order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemMixListReaderTest,
	"LingXuJie.ItemMixList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemMixListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJItemMixListDef>& All = LXJItemMixLists::All();
	if (!TestEqual(TEXT("reader returns all 65312 rows"), All.Num(), 65312))
	{
		return false;
	}
	int32 BadOrder = 0;
	int32 BadLookup = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		const FLXJItemMixListDef& Def = All[Index];
		if (Def.EntryId != Index + 1 || Def.RowName != FString::FromInt(Index + 1))
		{
			++BadOrder;
		}
		const FLXJItemMixListDef* Found = LXJItemMixLists::FindByEntryId(Index + 1);
		if (!Found || Found->EntryId != Def.EntryId || Found->RowName != Def.RowName
			|| Found->BaseItemId != Def.BaseItemId || Found->BaseItemName != Def.BaseItemName
			|| Found->ResultItemId != Def.ResultItemId || Found->ResultCount != Def.ResultCount
			|| Found->MaterialCount != Def.MaterialCount
			|| Found->Material1Id != Def.Material1Id || Found->Material6Qty != Def.Material6Qty)
		{
			++BadLookup;
		}
	}
	TestEqual(TEXT("catalog is in EntryId order 1..65312"), BadOrder, 0);
	TestEqual(TEXT("FindByEntryId finds every catalog row"), BadLookup, 0);
	TestEqual(TEXT("row 0 is EntryId 1"), All[0].EntryId, 1);
	TestEqual(TEXT("row 0 BaseItemId"), All[0].BaseItemId, 11000);
	TestEqual(TEXT("row 0 BaseItemName"), All[0].BaseItemName, TEXT("목검"));
	TestEqual(TEXT("row 0 Flag1"), All[0].Flag1, 1);
	TestEqual(TEXT("row 0 BaseCount"), All[0].BaseCount, 4);
	TestEqual(TEXT("row 0 ResultItemId"), All[0].ResultItemId, 11001);
	TestEqual(TEXT("row 0 ResultItemName"), All[0].ResultItemName, TEXT("목검+1"));
	TestEqual(TEXT("row 0 ResultCount"), All[0].ResultCount, 1);
	TestEqual(TEXT("row 0 Value7"), All[0].Value7, 227);
	TestEqual(TEXT("row 0 Value8"), All[0].Value8, 10000);
	TestEqual(TEXT("row 0 MaterialCount"), All[0].MaterialCount, 2);
	TestEqual(TEXT("row 0 Material1Id"), All[0].Material1Id, 11000);
	TestEqual(TEXT("row 0 Material1Name"), All[0].Material1Name, TEXT("목검"));
	TestEqual(TEXT("row 0 Material1Qty"), All[0].Material1Qty, 1);
	TestEqual(TEXT("row 0 Material2Id"), All[0].Material2Id, 50200);
	TestEqual(TEXT("row 0 Material6Id"), All[0].Material6Id, 0);
	TestEqual(TEXT("row 0 Material6Name"), All[0].Material6Name, TEXT(""));
	TestEqual(TEXT("row 0 Material6Qty"), All[0].Material6Qty, 0);
	TestEqual(TEXT("row 11883 is EntryId 11884"), All[11883].EntryId, 11884);
	TestEqual(TEXT("row 11883 BaseItemId"), All[11883].BaseItemId, 51500);
	TestEqual(TEXT("row 11883 BaseItemName"), All[11883].BaseItemName, TEXT("원석"));
	TestEqual(TEXT("row 11883 Flag1"), All[11883].Flag1, 0);
	TestEqual(TEXT("row 11883 BaseCount"), All[11883].BaseCount, 2);
	TestEqual(TEXT("row 11883 ResultItemId"), All[11883].ResultItemId, 51501);
	TestEqual(TEXT("row 11883 ResultItemName"), All[11883].ResultItemName, TEXT("원석+1"));
	TestEqual(TEXT("row 11883 ResultCount"), All[11883].ResultCount, 1);
	TestEqual(TEXT("row 11883 Value7"), All[11883].Value7, 200000);
	TestEqual(TEXT("row 11883 Value8"), All[11883].Value8, 10000);
	TestEqual(TEXT("row 11883 MaterialCount"), All[11883].MaterialCount, 1);
	TestEqual(TEXT("row 11883 Material1Id"), All[11883].Material1Id, 51500);
	TestEqual(TEXT("row 11883 Material1Name"), All[11883].Material1Name, TEXT("원석"));
	TestEqual(TEXT("row 11883 Material1Qty"), All[11883].Material1Qty, 1);
	TestEqual(TEXT("row 11883 Material2Id"), All[11883].Material2Id, 0);
	TestEqual(TEXT("row 11883 Material6Id"), All[11883].Material6Id, 0);
	TestEqual(TEXT("row 11883 Material6Name"), All[11883].Material6Name, TEXT(""));
	TestEqual(TEXT("row 11883 Material6Qty"), All[11883].Material6Qty, 0);
	TestEqual(TEXT("row 63429 is EntryId 63430"), All[63429].EntryId, 63430);
	TestEqual(TEXT("row 63429 BaseItemId"), All[63429].BaseItemId, 8211);
	TestEqual(TEXT("row 63429 BaseItemName"), All[63429].BaseItemName, TEXT("붉은호박"));
	TestEqual(TEXT("row 63429 Flag1"), All[63429].Flag1, 0);
	TestEqual(TEXT("row 63429 BaseCount"), All[63429].BaseCount, 2);
	TestEqual(TEXT("row 63429 ResultItemId"), All[63429].ResultItemId, 51120);
	TestEqual(TEXT("row 63429 ResultItemName"), All[63429].ResultItemName, TEXT("검은호박(1시간)"));
	TestEqual(TEXT("row 63429 ResultCount"), All[63429].ResultCount, 1);
	TestEqual(TEXT("row 63429 Value7"), All[63429].Value7, 500000);
	TestEqual(TEXT("row 63429 Value8"), All[63429].Value8, 10000);
	TestEqual(TEXT("row 63429 MaterialCount"), All[63429].MaterialCount, 4);
	TestEqual(TEXT("row 63429 Material1Id"), All[63429].Material1Id, 8212);
	TestEqual(TEXT("row 63429 Material1Name"), All[63429].Material1Name, TEXT("파란호박"));
	TestEqual(TEXT("row 63429 Material1Qty"), All[63429].Material1Qty, 1);
	TestEqual(TEXT("row 63429 Material2Id"), All[63429].Material2Id, 8213);
	TestEqual(TEXT("row 63429 Material6Id"), All[63429].Material6Id, 0);
	TestEqual(TEXT("row 63429 Material6Name"), All[63429].Material6Name, TEXT(""));
	TestEqual(TEXT("row 63429 Material6Qty"), All[63429].Material6Qty, 0);
	TestEqual(TEXT("row 63465 is EntryId 63466"), All[63465].EntryId, 63466);
	TestEqual(TEXT("row 63465 BaseItemId"), All[63465].BaseItemId, 51165);
	TestEqual(TEXT("row 63465 BaseItemName"), All[63465].BaseItemName, TEXT("길(吉)"));
	TestEqual(TEXT("row 63465 Flag1"), All[63465].Flag1, 0);
	TestEqual(TEXT("row 63465 BaseCount"), All[63465].BaseCount, 4);
	TestEqual(TEXT("row 63465 ResultItemId"), All[63465].ResultItemId, 51174);
	TestEqual(TEXT("row 63465 ResultItemName"), All[63465].ResultItemName, TEXT("은^s원숭이"));
	TestEqual(TEXT("row 63465 ResultCount"), All[63465].ResultCount, 1);
	TestEqual(TEXT("row 63465 Value7"), All[63465].Value7, 88888);
	TestEqual(TEXT("row 63465 Value8"), All[63465].Value8, 10000);
	TestEqual(TEXT("row 63465 MaterialCount"), All[63465].MaterialCount, 6);
	TestEqual(TEXT("row 63465 Material1Id"), All[63465].Material1Id, 51166);
	TestEqual(TEXT("row 63465 Material1Name"), All[63465].Material1Name, TEXT("상(祥)"));
	TestEqual(TEXT("row 63465 Material1Qty"), All[63465].Material1Qty, 1);
	TestEqual(TEXT("row 63465 Material2Id"), All[63465].Material2Id, 51167);
	TestEqual(TEXT("row 63465 Material6Id"), All[63465].Material6Id, 51171);
	TestEqual(TEXT("row 63465 Material6Name"), All[63465].Material6Name, TEXT("년(年)"));
	TestEqual(TEXT("row 63465 Material6Qty"), All[63465].Material6Qty, 1);
	TestEqual(TEXT("row 65311 is EntryId 65312"), All[65311].EntryId, 65312);
	TestEqual(TEXT("row 65311 BaseItemId"), All[65311].BaseItemId, 54031);
	TestEqual(TEXT("row 65311 BaseItemName"), All[65311].BaseItemName, TEXT("백호환^s주문서"));
	TestEqual(TEXT("row 65311 Flag1"), All[65311].Flag1, 1);
	TestEqual(TEXT("row 65311 BaseCount"), All[65311].BaseCount, 1);
	TestEqual(TEXT("row 65311 ResultItemId"), All[65311].ResultItemId, 33400);
	TestEqual(TEXT("row 65311 ResultItemName"), All[65311].ResultItemName, TEXT("백호환"));
	TestEqual(TEXT("row 65311 ResultCount"), All[65311].ResultCount, 1);
	TestEqual(TEXT("row 65311 Value7"), All[65311].Value7, 1);
	TestEqual(TEXT("row 65311 Value8"), All[65311].Value8, 10000);
	TestEqual(TEXT("row 65311 MaterialCount"), All[65311].MaterialCount, 6);
	TestEqual(TEXT("row 65311 Material1Id"), All[65311].Material1Id, 50105);
	TestEqual(TEXT("row 65311 Material1Name"), All[65311].Material1Name, TEXT("백호피"));
	TestEqual(TEXT("row 65311 Material1Qty"), All[65311].Material1Qty, 10);
	TestEqual(TEXT("row 65311 Material2Id"), All[65311].Material2Id, 54006);
	TestEqual(TEXT("row 65311 Material6Id"), All[65311].Material6Id, 54014);
	TestEqual(TEXT("row 65311 Material6Name"), All[65311].Material6Name, TEXT("기록의조각^s태"));
	TestEqual(TEXT("row 65311 Material6Qty"), All[65311].Material6Qty, 16);
	TestNull(TEXT("EntryId 0 is not a row"), LXJItemMixLists::FindByEntryId(0));
	TestNull(TEXT("EntryId 65313 is not a row"), LXJItemMixLists::FindByEntryId(65313));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
