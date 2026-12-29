#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJTitanMixList.h"
#include "LXJTitanMixListTable.h"
#include "Engine/DataTable.h"

// LXJ-643: the imported DataTable asset is the contract: the 1404 data rows of
// Resource/TitanMixList.bin (27 tab tokens per line, columns 21..26 empty on all rows and not
// emitted). Row name = decimal EntryId = 1-based source line ordinal 1..1404. Column names are
// candidate labels, not interpreted.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanMixListTableTest,
	"LingXuJie.TitanMixList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanMixListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_TitanMixList.DT_TitanMixList"));
	if (!TestNotNull(TEXT("titan mix list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 1404 TitanMixList.bin data rows are present"),
		Table->GetRowMap().Num(), 1404);

	// Every EntryId 1..1404 is present as an exact decimal row name.
	int32 MissingRows = 0;
	for (int32 EntryId = 1; EntryId <= 1404; ++EntryId)
	{
		const FString RowName = FString::FromInt(EntryId);
		const FLXJTitanMixListRow* Row = Table->FindRow<FLXJTitanMixListRow>(
			FName(*RowName), TEXT("TitanMixListTableTest"), false);
		if (!Row || Row->EntryId != EntryId)
		{
			++MissingRows;
		}
	}
	TestEqual(TEXT("decimal row names 1..1404 all exist and match EntryId"), MissingRows, 0);

	struct FAnchor
	{
		int32 EntryId;
		int32 BaseItemId;
		const TCHAR* BaseItemName;
		int32 BaseCount;
		int32 ResultItemId;
		const TCHAR* ResultItemName;
		int32 ResultCount;
		int32 Value6;
		int32 Value7;
		int32 MaterialCount;
		int32 Material1Id;
		const TCHAR* Material1Name;
		int32 Material1Qty;
		int32 Material2Id;
		const TCHAR* Material2Name;
		int32 Material2Qty;
		int32 Material3Id;
		const TCHAR* Material3Name;
		int32 Material3Qty;
		int32 Material4Id;
		const TCHAR* Material4Name;
		int32 Material4Qty;
	};
	const FAnchor Anchors[] = {
		{ 1, 41000, TEXT("[타이탄]쯔바이^s핸더"), 5, 41001, TEXT("[타이탄]쯔바이^s핸더+1"), 5,
		  5000, 2089, 3, 64160, TEXT("[타이탄]백금의^s정수"), 2, 50200, TEXT("강철"), 1,
		  64415, TEXT("[타이탄]영혼의가루"), 1, 0, TEXT(""), 0 },
		{ 1113, 64312, TEXT("[타이탄]C3급^s무기^s설계도"), 6, 41000, TEXT("[타이탄]쯔바이^s핸더"), 5,
		  10000, 10000, 4, 64160, TEXT("[타이탄]백금의^s정수"), 2, 50200, TEXT("강철"), 2,
		  50000, TEXT("현옥"), 3, 64414, TEXT("[타이탄]영혼결정"), 1 },
		{ 1131, 64322, TEXT("[타이탄]B3급^s무기^s설계도"), 6, 64414, TEXT("[타이탄]영혼결정"), 5,
		  0, 0, 1, 64414, TEXT("[타이탄]영혼결정"), 1, 0, TEXT(""), 0, 0, TEXT(""), 0,
		  0, TEXT(""), 0 },
		{ 1404, 64159, TEXT("[타이탄]가이아^s레그^s설계도"), 1, 64079, TEXT("[타이탄]가이아^s레그"), 5,
		  10000, 10000, 3, 64179, TEXT("[타이탄]최상급강화^s뇌정석의^s정수"), 2, 50107, TEXT("흑단목"), 6,
		  64416, TEXT("[타이탄]용매제"), 5, 0, TEXT(""), 0 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FString RowName = FString::FromInt(Anchor.EntryId);
		const FLXJTitanMixListRow* Row = Table->FindRow<FLXJTitanMixListRow>(
			FName(*RowName), TEXT("TitanMixListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), *RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryId"), *RowName), Row->EntryId, Anchor.EntryId);
		TestEqual(*FString::Printf(TEXT("row %s BaseItemId"), *RowName), Row->BaseItemId,
			Anchor.BaseItemId);
		TestEqual(*FString::Printf(TEXT("row %s BaseItemName"), *RowName), Row->BaseItemName,
			FString(Anchor.BaseItemName));
		TestEqual(*FString::Printf(TEXT("row %s BaseCount"), *RowName), Row->BaseCount,
			Anchor.BaseCount);
		TestEqual(*FString::Printf(TEXT("row %s ResultItemId"), *RowName), Row->ResultItemId,
			Anchor.ResultItemId);
		TestEqual(*FString::Printf(TEXT("row %s ResultItemName"), *RowName), Row->ResultItemName,
			FString(Anchor.ResultItemName));
		TestEqual(*FString::Printf(TEXT("row %s ResultCount"), *RowName), Row->ResultCount,
			Anchor.ResultCount);
		TestEqual(*FString::Printf(TEXT("row %s Value6"), *RowName), Row->Value6, Anchor.Value6);
		TestEqual(*FString::Printf(TEXT("row %s Value7"), *RowName), Row->Value7, Anchor.Value7);
		TestEqual(*FString::Printf(TEXT("row %s MaterialCount"), *RowName), Row->MaterialCount,
			Anchor.MaterialCount);
		TestEqual(*FString::Printf(TEXT("row %s Material1Id"), *RowName), Row->Material1Id,
			Anchor.Material1Id);
		TestEqual(*FString::Printf(TEXT("row %s Material1Name"), *RowName), Row->Material1Name,
			FString(Anchor.Material1Name));
		TestEqual(*FString::Printf(TEXT("row %s Material1Qty"), *RowName), Row->Material1Qty,
			Anchor.Material1Qty);
		TestEqual(*FString::Printf(TEXT("row %s Material2Id"), *RowName), Row->Material2Id,
			Anchor.Material2Id);
		TestEqual(*FString::Printf(TEXT("row %s Material2Name"), *RowName), Row->Material2Name,
			FString(Anchor.Material2Name));
		TestEqual(*FString::Printf(TEXT("row %s Material2Qty"), *RowName), Row->Material2Qty,
			Anchor.Material2Qty);
		TestEqual(*FString::Printf(TEXT("row %s Material3Id"), *RowName), Row->Material3Id,
			Anchor.Material3Id);
		TestEqual(*FString::Printf(TEXT("row %s Material3Name"), *RowName), Row->Material3Name,
			FString(Anchor.Material3Name));
		TestEqual(*FString::Printf(TEXT("row %s Material3Qty"), *RowName), Row->Material3Qty,
			Anchor.Material3Qty);
		TestEqual(*FString::Printf(TEXT("row %s Material4Id"), *RowName), Row->Material4Id,
			Anchor.Material4Id);
		TestEqual(*FString::Printf(TEXT("row %s Material4Name"), *RowName), Row->Material4Name,
			FString(Anchor.Material4Name));
		TestEqual(*FString::Printf(TEXT("row %s Material4Qty"), *RowName), Row->Material4Qty,
			Anchor.Material4Qty);
	}

	// Whole-table invariants measured from the source file.
	TSet<int32> BaseIds;
	TSet<int32> ResultIds;
	TSet<FString> BaseNames;
	TSet<FString> ResultNames;
	TSet<int32> Value7s;
	TSet<int32> SlotIds[4];
	TMap<int32, int32> BaseCounts;
	TMap<int32, int32> Value6s;
	TMap<int32, int32> MaterialCounts;
	TMap<FString, int32> TokenSignatures;
	int32 BadResultCount = 0;
	int32 BadSlotCounts = 0;
	int32 BadEmptyTriples = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJTitanMixListRow* Row = Table->FindRow<FLXJTitanMixListRow>(Pair.Key,
			TEXT("TitanMixListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		BaseIds.Add(Row->BaseItemId);
		ResultIds.Add(Row->ResultItemId);
		BaseNames.Add(Row->BaseItemName);
		ResultNames.Add(Row->ResultItemName);
		Value7s.Add(Row->Value7);
		BaseCounts.FindOrAdd(Row->BaseCount)++;
		Value6s.FindOrAdd(Row->Value6)++;
		MaterialCounts.FindOrAdd(Row->MaterialCount)++;
		if (Row->ResultCount != 5)
		{
			++BadResultCount;
		}
		SlotIds[0].Add(Row->Material1Id);
		SlotIds[1].Add(Row->Material2Id);
		SlotIds[2].Add(Row->Material3Id);
		SlotIds[3].Add(Row->Material4Id);
		const int32 NonEmpty = (Row->Material1Id != 0 ? 1 : 0) + (Row->Material2Id != 0 ? 1 : 0)
			+ (Row->Material3Id != 0 ? 1 : 0) + (Row->Material4Id != 0 ? 1 : 0);
		if (NonEmpty != Row->MaterialCount)
		{
			++BadSlotCounts;
		}
		const bool bSlot2Empty = Row->Material2Id == 0 && Row->Material2Name.IsEmpty()
			&& Row->Material2Qty == 0;
		const bool bSlot3Empty = Row->Material3Id == 0 && Row->Material3Name.IsEmpty()
			&& Row->Material3Qty == 0;
		const bool bSlot4Empty = Row->Material4Id == 0 && Row->Material4Name.IsEmpty()
			&& Row->Material4Qty == 0;
		if (!bSlot2Empty || !bSlot3Empty || !bSlot4Empty)
		{
			if ((Row->Material2Id != 0 && Row->Material2Name.IsEmpty())
				|| (Row->Material3Id != 0 && Row->Material3Name.IsEmpty())
				|| (Row->Material4Id != 0 && Row->Material4Name.IsEmpty()))
			{
				++BadEmptyTriples;
			}
		}
		const FString Signature = FString::Printf(TEXT("%d|%s|%d|%d|%s|%d|%d|%d|%d|%d|%s|%d|%d|%s|%d|%d|%s|%d|%d|%s|%d"),
			Row->BaseItemId, *Row->BaseItemName, Row->BaseCount, Row->ResultItemId,
			*Row->ResultItemName, Row->ResultCount, Row->Value6, Row->Value7, Row->MaterialCount,
			Row->Material1Id, *Row->Material1Name, Row->Material1Qty, Row->Material2Id,
			*Row->Material2Name, Row->Material2Qty, Row->Material3Id, *Row->Material3Name,
			Row->Material3Qty, Row->Material4Id, *Row->Material4Name, Row->Material4Qty);
		TokenSignatures.FindOrAdd(Signature)++;
	}
	TestEqual(TEXT("distinct BaseItemId"), BaseIds.Num(), 774);
	TestEqual(TEXT("distinct ResultItemId"), ResultIds.Num(), 881);
	TestEqual(TEXT("distinct BaseItemName"), BaseNames.Num(), 762);
	TestEqual(TEXT("distinct ResultItemName"), ResultNames.Num(), 881);
	TestEqual(TEXT("distinct Value7"), Value7s.Num(), 42);
	TestEqual(TEXT("distinct Material1Id"), SlotIds[0].Num() - (SlotIds[0].Contains(0) ? 1 : 0), 21);
	TestEqual(TEXT("distinct Material2Id"), SlotIds[1].Num() - (SlotIds[1].Contains(0) ? 1 : 0), 19);
	TestEqual(TEXT("distinct Material3Id"), SlotIds[2].Num() - (SlotIds[2].Contains(0) ? 1 : 0), 10);
	TestEqual(TEXT("distinct Material4Id"), SlotIds[3].Num() - (SlotIds[3].Contains(0) ? 1 : 0), 2);
	TestEqual(TEXT("ResultCount is literal 5 on all rows"), BadResultCount, 0);
	TestEqual(TEXT("MaterialCount matches the non-empty slots"), BadSlotCounts, 0);
	TestEqual(TEXT("no partially empty material triple"), BadEmptyTriples, 0);
	TestEqual(TEXT("BaseCount 1 rows"), BaseCounts.FindRef(1), 596);
	TestEqual(TEXT("BaseCount 5 rows"), BaseCounts.FindRef(5), 480);
	TestEqual(TEXT("BaseCount 4 rows"), BaseCounts.FindRef(4), 128);
	TestEqual(TEXT("BaseCount 6 rows"), BaseCounts.FindRef(6), 90);
	TestEqual(TEXT("BaseCount 2 rows"), BaseCounts.FindRef(2), 62);
	TestEqual(TEXT("BaseCount 12 rows"), BaseCounts.FindRef(12), 48);
	TestEqual(TEXT("BaseCount distinct values"), BaseCounts.Num(), 6);
	TestEqual(TEXT("Value6 10000 rows"), Value6s.FindRef(10000), 676);
	TestEqual(TEXT("Value6 5000 rows"), Value6s.FindRef(5000), 200);
	TestEqual(TEXT("Value6 10500 rows"), Value6s.FindRef(10500), 200);
	TestEqual(TEXT("Value6 22050 rows"), Value6s.FindRef(22050), 200);
	TestEqual(TEXT("Value6 0 rows"), Value6s.FindRef(0), 128);
	TestEqual(TEXT("MaterialCount 3 rows"), MaterialCounts.FindRef(3), 1204);
	TestEqual(TEXT("MaterialCount 1 rows"), MaterialCounts.FindRef(1), 128);
	TestEqual(TEXT("MaterialCount 4 rows"), MaterialCounts.FindRef(4), 72);
	int32 DuplicateGroups = 0;
	int32 DuplicateRows = 0;
	int32 DuplicateMax = 0;
	for (const TPair<FString, int32>& Pair : TokenSignatures)
	{
		if (Pair.Value > 1)
		{
			++DuplicateGroups;
			DuplicateRows += Pair.Value;
			DuplicateMax = FMath::Max(DuplicateMax, Pair.Value);
		}
	}
	TestEqual(TEXT("exact duplicate row groups"), DuplicateGroups, 40);
	TestEqual(TEXT("rows in exact duplicate groups"), DuplicateRows, 128);
	TestEqual(TEXT("largest exact duplicate group"), DuplicateMax, 6);

	TestEqual(TEXT("entry 0 is not a row"),
		Table->FindRow<FLXJTitanMixListRow>(FName(TEXT("0")), TEXT("TitanMixListTableTest"),
			false) != nullptr ? 1 : 0, 0);
	TestEqual(TEXT("entry 1405 is not a row"),
		Table->FindRow<FLXJTitanMixListRow>(FName(TEXT("1405")), TEXT("TitanMixListTableTest"),
			false) != nullptr ? 1 : 0, 0);
	return true;
}

// LXJ-643: the read-only reader returns the same contract in EntryId order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJTitanMixListReaderTest,
	"LingXuJie.TitanMixList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJTitanMixListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJTitanMixListDef>& All = LXJTitanMixLists::All();
	if (!TestEqual(TEXT("reader returns all 1404 rows"), All.Num(), 1404))
	{
		return false;
	}
	int32 BadOrder = 0;
	int32 BadLookup = 0;
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		const FLXJTitanMixListDef& Def = All[Index];
		if (Def.EntryId != Index + 1 || Def.RowName != FString::FromInt(Index + 1))
		{
			++BadOrder;
		}
		const FLXJTitanMixListDef* Found = LXJTitanMixLists::FindByEntryId(Index + 1);
		if (!Found || Found->EntryId != Def.EntryId || Found->RowName != Def.RowName
			|| Found->BaseItemId != Def.BaseItemId || Found->BaseItemName != Def.BaseItemName
			|| Found->ResultItemId != Def.ResultItemId
			|| Found->Material1Id != Def.Material1Id
			|| Found->Material4Qty != Def.Material4Qty)
		{
			++BadLookup;
		}
	}
	TestEqual(TEXT("catalog is in EntryId order 1..1404"), BadOrder, 0);
	TestEqual(TEXT("FindByEntryId finds every catalog row"), BadLookup, 0);

	TestEqual(TEXT("row 0 is EntryId 1"), All[0].EntryId, 1);
	TestEqual(TEXT("row 0 BaseItemId"), All[0].BaseItemId, 41000);
	TestEqual(TEXT("row 0 BaseItemName"), All[0].BaseItemName,
		FString(TEXT("[타이탄]쯔바이^s핸더")));
	TestEqual(TEXT("row 0 BaseCount"), All[0].BaseCount, 5);
	TestEqual(TEXT("row 0 ResultItemId"), All[0].ResultItemId, 41001);
	TestEqual(TEXT("row 0 Value6"), All[0].Value6, 5000);
	TestEqual(TEXT("row 0 Value7"), All[0].Value7, 2089);
	TestEqual(TEXT("row 0 MaterialCount"), All[0].MaterialCount, 3);
	TestEqual(TEXT("row 0 Material4Id literal zero"), All[0].Material4Id, 0);
	TestTrue(TEXT("row 0 Material4Name empty"), All[0].Material4Name.IsEmpty());
	TestEqual(TEXT("row 0 Material4Qty literal zero"), All[0].Material4Qty, 0);
	TestEqual(TEXT("row 1112 is EntryId 1113"), All[1112].EntryId, 1113);
	TestEqual(TEXT("row 1112 BaseItemId"), All[1112].BaseItemId, 64312);
	TestEqual(TEXT("row 1112 Material4Id"), All[1112].Material4Id, 64414);
	TestEqual(TEXT("row 1112 Material4Qty"), All[1112].Material4Qty, 1);
	TestEqual(TEXT("row 1130 is EntryId 1131"), All[1130].EntryId, 1131);
	TestEqual(TEXT("row 1130 BaseCount"), All[1130].BaseCount, 6);
	TestEqual(TEXT("row 1130 Value6 literal zero"), All[1130].Value6, 0);
	TestEqual(TEXT("row 1130 Value7 literal zero"), All[1130].Value7, 0);
	TestEqual(TEXT("row 1130 MaterialCount"), All[1130].MaterialCount, 1);
	TestEqual(TEXT("row 1130 Material2Id literal zero"), All[1130].Material2Id, 0);
	TestTrue(TEXT("row 1130 Material2Name empty"), All[1130].Material2Name.IsEmpty());
	TestEqual(TEXT("row 1403 is EntryId 1404"), All[1403].EntryId, 1404);
	TestEqual(TEXT("row 1403 BaseItemId"), All[1403].BaseItemId, 64159);
	TestEqual(TEXT("row 1403 ResultItemId"), All[1403].ResultItemId, 64079);
	TestEqual(TEXT("row 1403 Material3Id"), All[1403].Material3Id, 64416);
	TestEqual(TEXT("row 1403 Material3Qty"), All[1403].Material3Qty, 5);
	TestEqual(TEXT("row 1403 Material4Id literal zero"), All[1403].Material4Id, 0);
	TestNull(TEXT("EntryId 0 is not a row"), LXJTitanMixLists::FindByEntryId(0));
	TestNull(TEXT("EntryId 1405 is not a row"), LXJTitanMixLists::FindByEntryId(1405));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
