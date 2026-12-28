#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJItemReinforces.h"
#include "LXJItemReinforceListTable.h"
#include "LXJItemTable.h"
#include "Engine/DataTable.h"

// LXJ-622: the imported DataTable asset is the contract: the 40 client itemReinforceList.bin lines
// (4 tab fields: ItemId, Code, Value1, Value2), keyed by the decimal ItemId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemReinforceListTableTest, "LingXuJie.ItemReinforceList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemReinforceListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_ItemReinforceList.DT_ItemReinforceList"));
	if (!TestNotNull(TEXT("item reinforce list table loads"), Table))
	{
		return false;
	}
	UDataTable* ItemTable = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Item.DT_Item"));
	if (!TestNotNull(TEXT("item table loads"), ItemTable))
	{
		return false;
	}
	TestEqual(TEXT("all 40 client itemReinforceList.bin rows are present"), Table->GetRowMap().Num(), 40);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 ItemId;
		int32 Code;
		const TCHAR* Value1;
		const TCHAR* Value2;
	};
	const FAnchor Anchors[] = {
		{ TEXT("50000"), 50000, 20, TEXT("120.0"), TEXT("1.20") },
		{ TEXT("50001"), 50001, 15, TEXT("0.30"), TEXT("0.0030") },
		{ TEXT("50010"), 50010, 7, TEXT("1666.7"), TEXT("16.67") },
		{ TEXT("50019"), 50019, 12, TEXT("12.0"), TEXT("0.120") },
		{ TEXT("50050"), 50050, 20, TEXT("240.0"), TEXT("2.40") },
		{ TEXT("50060"), 50060, 7, TEXT("3333.3"), TEXT("33.33") },
		{ TEXT("50069"), 50069, 12, TEXT("24.0"), TEXT("0.240") },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJItemReinforceListRow* Row = Table->FindRow<FLXJItemReinforceListRow>(FName(Anchor.RowName), TEXT("ItemReinforceListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s ItemId"), *Tag), Row->ItemId, Anchor.ItemId);
		TestEqual(*FString::Printf(TEXT("%s Code"), *Tag), Row->Code, Anchor.Code);
		TestEqual(*FString::Printf(TEXT("%s Value1"), *Tag), Row->Value1, FString(Anchor.Value1));
		TestEqual(*FString::Printf(TEXT("%s Value2"), *Tag), Row->Value2, FString(Anchor.Value2));
	}

	int32 BadRowNames = 0;
	int32 BadCodes = 0;
	int32 ItemRefsResolved = 0;
	int32 BlockOne = 0;
	int32 BlockTwo = 0;
	TSet<int32> ItemIds;
	TSet<FString> Value1Texts;
	TSet<FString> Value2Texts;
	TMap<int32, int32> CodeCounts;
	TMap<int32, const FLXJItemReinforceListRow*> RowsById;

	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJItemReinforceListRow* Row = Table->FindRow<FLXJItemReinforceListRow>(Pair.Key, TEXT("ItemReinforceListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		if (Pair.Key.ToString() != FString::FromInt(Row->ItemId))
		{
			++BadRowNames;
		}
		if (Row->Code < 1 || Row->Code > 20)
		{
			++BadCodes;
		}
		ItemIds.Add(Row->ItemId);
		Value1Texts.Add(Row->Value1);
		Value2Texts.Add(Row->Value2);
		CodeCounts.FindOrAdd(Row->Code) += 1;
		RowsById.Add(Row->ItemId, Row);
		if (Row->ItemId >= 50000 && Row->ItemId <= 50019)
		{
			++BlockOne;
		}
		if (Row->ItemId >= 50050 && Row->ItemId <= 50069)
		{
			++BlockTwo;
		}
		if (ItemTable->FindRow<FLXJItemRow>(FName(*FString::FromInt(Row->ItemId)), TEXT("ItemReinforceListTableTest"), false))
		{
			++ItemRefsResolved;
		}
	}

	TestEqual(TEXT("every row name is the decimal ItemId"), BadRowNames, 0);
	TestEqual(TEXT("40 distinct ItemIds"), ItemIds.Num(), 40);
	TestEqual(TEXT("every Code is within 1..20"), BadCodes, 0);
	TestEqual(TEXT("ItemId rows in 50000..50019"), BlockOne, 20);
	TestEqual(TEXT("ItemId rows in 50050..50069"), BlockTwo, 20);
	TestEqual(TEXT("ItemIds that resolve in DT_Item"), ItemRefsResolved, 40);
	TestEqual(TEXT("15 distinct Value1 texts"), Value1Texts.Num(), 15);
	TestEqual(TEXT("15 distinct Value2 texts"), Value2Texts.Num(), 15);
	for (int32 Code = 1; Code <= 20; ++Code)
	{
		TestEqual(*FString::Printf(TEXT("Code %d row count"), Code), CodeCounts.FindRef(Code), 2);
	}

	// The measured pair relation (not interpreted): for i = 0..19 the rows 50000+i and 50050+i
	// carry the same Code and Value1/Value2 double on 19/20 pairs; the only exception is
	// 50010 (1666.7, 16.67) -> 50060 (3333.3, 33.33).
	int32 DoubledValue1 = 0;
	int32 DoubledValue2 = 0;
	int32 SameCode = 0;
	int32 ExceptionPairs = 0;
	for (int32 Offset = 0; Offset < 20; ++Offset)
	{
		const FLXJItemReinforceListRow* const* Low = RowsById.Find(50000 + Offset);
		const FLXJItemReinforceListRow* const* High = RowsById.Find(50050 + Offset);
		if (!Low || !High)
		{
			continue;
		}
		if ((*Low)->Code == (*High)->Code)
		{
			++SameCode;
		}
		const double LowV1 = FCString::Atod(*(*Low)->Value1);
		const double HighV1 = FCString::Atod(*(*High)->Value1);
		const double LowV2 = FCString::Atod(*(*Low)->Value2);
		const double HighV2 = FCString::Atod(*(*High)->Value2);
		const bool bDoubleV1 = FMath::IsNearlyEqual(HighV1, LowV1 * 2.0, 0.001);
		const bool bDoubleV2 = FMath::IsNearlyEqual(HighV2, LowV2 * 2.0, 0.001);
		if (bDoubleV1)
		{
			++DoubledValue1;
		}
		if (bDoubleV2)
		{
			++DoubledValue2;
		}
		if (!bDoubleV1 && !bDoubleV2)
		{
			TestTrue(TEXT("only pair 50010/50060 is the doubling exception"), (50000 + Offset) == 50010);
			++ExceptionPairs;
		}
	}
	TestEqual(TEXT("pairs with the same Code"), SameCode, 20);
	TestEqual(TEXT("pairs whose Value1 doubles"), DoubledValue1, 19);
	TestEqual(TEXT("pairs whose Value2 doubles"), DoubledValue2, 19);
	TestEqual(TEXT("pairs that are the doubling exception"), ExceptionPairs, 1);

	// The measured relation Value2 == Value1 / 100 holds exactly on 38/40 rows; exceptions are
	// 50010 (16.67 vs 16.667) and 50060 (33.33 vs 33.333).
	int32 DivHundred = 0;
	int32 DivHundredExceptions = 0;
	for (const TPair<int32, const FLXJItemReinforceListRow*>& Entry : RowsById)
	{
		const double V1 = FCString::Atod(*Entry.Value->Value1);
		const double V2 = FCString::Atod(*Entry.Value->Value2);
		if (FMath::IsNearlyEqual(V2, V1 / 100.0, 0.001))
		{
			++DivHundred;
		}
		else
		{
			TestTrue(TEXT("only 50010 and 50060 break Value2 == Value1 / 100"), Entry.Key == 50010 || Entry.Key == 50060);
			++DivHundredExceptions;
		}
	}
	TestEqual(TEXT("rows where Value2 equals Value1 / 100"), DivHundred, 38);
	TestEqual(TEXT("rows that break Value2 == Value1 / 100"), DivHundredExceptions, 2);
	return true;
}

// LXJ-622: the C++ reader is filled from DT_ItemReinforceList, keeps a deterministic ItemId
// ascending order and exposes FindByItemId.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemReinforceListReaderTest, "LingXuJie.ItemReinforceList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemReinforceListReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 40 rows"), LXJItemReinforces::All().Num(), 40);
	if (LXJItemReinforces::All().Num() == 40)
	{
		const FLXJItemReinforceListDef& First = LXJItemReinforces::All()[0];
		TestEqual(TEXT("first row is ItemId 50000"), First.ItemId, 50000);
		TestEqual(TEXT("first row Code"), First.Code, 20);
		TestEqual(TEXT("first row Value1"), First.Value1, FString(TEXT("120.0")));
		TestEqual(TEXT("first row Value2"), First.Value2, FString(TEXT("1.20")));
		const FLXJItemReinforceListDef& Last = LXJItemReinforces::All()[39];
		TestEqual(TEXT("last row is ItemId 50069"), Last.ItemId, 50069);
		TestEqual(TEXT("last row Code"), Last.Code, 12);
		TestEqual(TEXT("last row Value1"), Last.Value1, FString(TEXT("24.0")));
		TestEqual(TEXT("last row Value2"), Last.Value2, FString(TEXT("0.240")));

		bool bAscending = true;
		bool bLookupsMatch = true;
		for (int32 Index = 0; Index < LXJItemReinforces::All().Num(); ++Index)
		{
			const FLXJItemReinforceListDef& Def = LXJItemReinforces::All()[Index];
			if (Index > 0 && LXJItemReinforces::All()[Index - 1].ItemId >= Def.ItemId)
			{
				bAscending = false;
			}
			if (LXJItemReinforces::FindByItemId(Def.ItemId) != &Def)
			{
				bLookupsMatch = false;
			}
		}
		TestTrue(TEXT("All() is sorted by ItemId ascending"), bAscending);
		TestTrue(TEXT("FindByItemId returns every row of All()"), bLookupsMatch);

		const FLXJItemReinforceListDef* SortedFalse = nullptr;
		int32 Previous = -1;
		for (const FLXJItemReinforceListDef& Def : LXJItemReinforces::All())
		{
			if (Def.ItemId <= Previous)
			{
				SortedFalse = &Def;
			}
			Previous = Def.ItemId;
		}
		TestNull(TEXT("ItemId never repeats"), SortedFalse);
	}
	else
	{
		TestTrue(TEXT("empty catalog when the table is missing"), LXJItemReinforces::All().Num() == 0);
	}
	const FLXJItemReinforceListDef* Hit = LXJItemReinforces::FindByItemId(50010);
	if (TestNotNull(TEXT("FindByItemId(50010) hits"), Hit))
	{
		TestEqual(TEXT("50010 Code"), Hit->Code, 7);
		TestEqual(TEXT("50010 Value1"), Hit->Value1, FString(TEXT("1666.7")));
		TestEqual(TEXT("50010 Value2"), Hit->Value2, FString(TEXT("16.67")));
	}
	const FLXJItemReinforceListDef* HitHigh = LXJItemReinforces::FindByItemId(50060);
	if (TestNotNull(TEXT("FindByItemId(50060) hits"), HitHigh))
	{
		TestEqual(TEXT("50060 Code"), HitHigh->Code, 7);
		TestEqual(TEXT("50060 Value1"), HitHigh->Value1, FString(TEXT("3333.3")));
		TestEqual(TEXT("50060 Value2"), HitHigh->Value2, FString(TEXT("33.33")));
	}
	TestNull(TEXT("FindByItemId(50020) misses (gap between the two runs)"), LXJItemReinforces::FindByItemId(50020));
	TestNull(TEXT("FindByItemId(50049) misses (gap between the two runs)"), LXJItemReinforces::FindByItemId(50049));
	TestNull(TEXT("FindByItemId(0) misses"), LXJItemReinforces::FindByItemId(0));
	TestNull(TEXT("FindByItemId(50070) misses"), LXJItemReinforces::FindByItemId(50070));
	return true;
}

#endif
