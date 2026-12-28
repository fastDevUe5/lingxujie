#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJDealCashItems.h"
#include "LXJDealCashItemTable.h"
#include "LXJItemTable.h"
#include "Engine/DataTable.h"

// LXJ-617: the imported DataTable asset is the contract: the 368 client DealCashItem_N.bin rows
// (11 #TAB blocks of #CASHITEM entries) keyed by their decimal CashID, with the literal tab
// labels, display lines, prices, limit fields and the measured column relations.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJDealCashItemTableTest, "LingXuJie.DealCashItem.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJDealCashItemTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_DealCashItem.DT_DealCashItem"));
	if (!TestNotNull(TEXT("deal cash item table loads"), Table))
	{
		return false;
	}
	UDataTable* ItemTable = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Item.DT_Item"));
	if (!TestNotNull(TEXT("item table loads"), ItemTable))
	{
		return false;
	}
	TestEqual(TEXT("all 368 client DealCashItem_N.bin rows are present"), Table->GetRowMap().Num(), 368);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 CashId;
		int32 TabIndex;
		int32 Pos;
		int32 ItemIdx;
		int32 Count;
		int32 CashPrice;
		int32 CouponPrice;
		int32 LimitKind;
		int32 LimitCount;
		bool bName2IsNone;
	};
	const FAnchor Anchors[] = {
		{ TEXT("160966001"), 160966001, 0, 0, 60966, 1, 2200, 0, 9, 1, false },
		{ TEXT("260969001"), 260969001, 0, 10, 60969, 1, 0, 385, 1, 1, false },
		{ TEXT("260626001"), 260626001, 0, 13, 60626, 1, 0, 245, 1, 1, false },
		{ TEXT("162196001"), 162196001, 1, 0, 62196, 1, 550, 0, 1, 20, false },
		{ TEXT("162196100"), 162196100, 1, 6, 62196, 100, 53000, 0, 1, 20, false },
		{ TEXT("153900001"), 153900001, 3, 30, 53900, 1, 980, 0, 0, 0, true },
		{ TEXT("160620010"), 160620010, 3, 1, 60620, 10, 3150, 0, 0, 0, false },
		{ TEXT("153905001"), 153905001, 3, 44, 53905, 1, 12070, 0, 0, 0, false },
		{ TEXT("160100001"), 160100001, 4, 0, 60100, 1, 140, 0, 0, 0, false },
		{ TEXT("160500050"), 160500050, 4, 16, 60500, 50, 2500, 0, 0, 0, false },
		{ TEXT("161466005"), 161466005, 4, 21, 61466, 5, 880, 0, 0, 0, false },
		{ TEXT("260501010"), 260501010, 4, 34, 60501, 10, 0, 1000, 0, 0, false },
		{ TEXT("161203001"), 161203001, 7, 0, 61203, 1, 2750, 0, 0, 0, false },
		{ TEXT("261100001"), 261100001, 7, 84, 61100, 1, 0, 795, 0, 0, false },
		{ TEXT("260780001"), 260780001, 10, 35, 60780, 1, 0, 1134, 0, 0, true },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJDealCashItemRow* Row = Table->FindRow<FLXJDealCashItemRow>(FName(Anchor.RowName), TEXT("DealCashItemTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s CashId"), *Tag), Row->CashId, Anchor.CashId);
		TestEqual(*FString::Printf(TEXT("%s TabIndex"), *Tag), Row->TabIndex, Anchor.TabIndex);
		TestEqual(*FString::Printf(TEXT("%s Pos"), *Tag), Row->Pos, Anchor.Pos);
		TestEqual(*FString::Printf(TEXT("%s ItemIdx"), *Tag), Row->ItemIdx, Anchor.ItemIdx);
		TestEqual(*FString::Printf(TEXT("%s Count"), *Tag), Row->Count, Anchor.Count);
		TestEqual(*FString::Printf(TEXT("%s CashPrice"), *Tag), Row->CashPrice, Anchor.CashPrice);
		TestEqual(*FString::Printf(TEXT("%s CouponPrice"), *Tag), Row->CouponPrice, Anchor.CouponPrice);
		TestEqual(*FString::Printf(TEXT("%s LimitKind"), *Tag), Row->LimitKind, Anchor.LimitKind);
		TestEqual(*FString::Printf(TEXT("%s LimitCount"), *Tag), Row->LimitCount, Anchor.LimitCount);
		TestEqual(*FString::Printf(TEXT("%s NameLine2 is NONE"), *Tag),
			Row->NameLine2 == TEXT("NONE"), Anchor.bName2IsNone);
		TestTrue(*FString::Printf(TEXT("%s NameLine1 is not empty"), *Tag), !Row->NameLine1.IsEmpty());
		TestTrue(*FString::Printf(TEXT("%s TabName is not empty"), *Tag), !Row->TabName.IsEmpty());
	}

	const int32 ExpectedTabRows[11] = { 13, 3, 8, 29, 21, 63, 40, 74, 62, 33, 22 };
	const int32 ExpectedPosMax[11] = { 13, 6, 10, 44, 34, 67, 53, 84, 69, 44, 35 };
	const int32 ExpectedTabNameLen[11] = { 6, 6, 3, 5, 5, 2, 2, 2, 2, 2, 2 };
	int32 TabRows[11] = { 0 };
	int32 TabPosMax[11] = { 0 };
	TSet<int32> TabPositions[11];
	TSet<FString> TabNames;
	TSet<int32> CashIds;
	int32 BadRowNames = 0;
	int32 BadTabNames = 0;
	int32 BadTabNameLengths = 0;
	int32 DuplicateTabPositions = 0;

	int32 CashPriceRows = 0;
	int32 CouponPriceRows = 0;
	int32 BadPriceRows = 0;
	int32 BadLeadingDigitRows = 0;
	int32 NonZeroOriginalPrice = 0;
	int32 NonZeroBuyRight = 0;
	int32 LimitZeroPairs = 0;
	int32 LimitNonZeroPairs = 0;
	int32 BadLimitPairs = 0;
	int32 BadLimitKindRows = 0;
	int32 BadLimitCountRows = 0;

	int32 ItemRefsResolved = 0;
	TSet<int32> ItemRefs;
	int32 Name1PrefixRows = 0;
	int32 Name1EqualRows = 0;
	int32 Name1Name2EqualRows = 0;
	int32 Name1OptionalName2EqualRows = 0;
	int32 Name2NoneRows = 0;

	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJDealCashItemRow* Row = Table->FindRow<FLXJDealCashItemRow>(Pair.Key, TEXT("DealCashItemTableTest"), false);
		if (!Row)
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), *Pair.Key.ToString());
		if (Pair.Key.ToString() != FString::FromInt(Row->CashId))
		{
			++BadRowNames;
		}
		CashIds.Add(Row->CashId);
		if (Row->TabIndex < 0 || Row->TabIndex > 10)
		{
			++BadTabNames;
			continue;
		}
		++TabRows[Row->TabIndex];
		TabNames.Add(Row->TabName);
		if (Row->TabName.Len() != ExpectedTabNameLen[Row->TabIndex])
		{
			++BadTabNameLengths;
		}
		if (TabRows[Row->TabIndex] == 1)
		{
			TabPosMax[Row->TabIndex] = Row->Pos;
		}
		else
		{
			TabPosMax[Row->TabIndex] = FMath::Max(TabPosMax[Row->TabIndex], Row->Pos);
		}
		{
			bool bAlreadyThere = false;
			TabPositions[Row->TabIndex].Add(Row->Pos, &bAlreadyThere);
			if (bAlreadyThere)
			{
				++DuplicateTabPositions;
			}
		}

		const bool bCashPositive = Row->CashPrice > 0;
		const bool bCouponPositive = Row->CouponPrice > 0;
		if (bCashPositive == bCouponPositive)
		{
			++BadPriceRows;
		}
		if (bCashPositive)
		{
			++CashPriceRows;
			if (!FString::FromInt(Row->CashId).StartsWith(TEXT("1")))
			{
				++BadLeadingDigitRows;
			}
		}
		if (bCouponPositive)
		{
			++CouponPriceRows;
			if (!FString::FromInt(Row->CashId).StartsWith(TEXT("2")))
			{
				++BadLeadingDigitRows;
			}
		}
		if (Row->OriginalPrice != 0)
		{
			++NonZeroOriginalPrice;
		}
		if (Row->BuyRight != 0)
		{
			++NonZeroBuyRight;
		}
		if ((Row->LimitKind == 0) != (Row->LimitCount == 0))
		{
			++BadLimitPairs;
		}
		if (Row->LimitKind == 0)
		{
			++LimitZeroPairs;
		}
		else
		{
			++LimitNonZeroPairs;
		}
		if (Row->LimitKind != 0 && Row->LimitKind != 1 && Row->LimitKind != 3 && Row->LimitKind != 9)
		{
			++BadLimitKindRows;
		}
		if (Row->LimitCount != 0 && Row->LimitCount != 1 && Row->LimitCount != 3
			&& Row->LimitCount != 5 && Row->LimitCount != 10 && Row->LimitCount != 20)
		{
			++BadLimitCountRows;
		}

		ItemRefs.Add(Row->ItemIdx);
		const FLXJItemRow* Item = ItemTable->FindRow<FLXJItemRow>(FName(*FString::FromInt(Row->ItemIdx)), TEXT("DealCashItemTableTest"), false);
		if (Item)
		{
			++ItemRefsResolved;
			if (Item->DisplayName.StartsWith(Row->NameLine1))
			{
				++Name1PrefixRows;
			}
			if (Row->NameLine1 == Item->DisplayName)
			{
				++Name1EqualRows;
			}
			if (Row->NameLine1 + Row->NameLine2 == Item->DisplayName)
			{
				++Name1Name2EqualRows;
			}
			const FString OptionalName2 = (Row->NameLine2 == TEXT("NONE")) ? FString() : Row->NameLine2;
			if (Row->NameLine1 + OptionalName2 == Item->DisplayName)
			{
				++Name1OptionalName2EqualRows;
			}
		}
		if (Row->NameLine2 == TEXT("NONE"))
		{
			++Name2NoneRows;
		}
	}

	TestEqual(TEXT("every row name is the decimal CashId"), BadRowNames, 0);
	TestEqual(TEXT("368 distinct CashIds"), CashIds.Num(), 368);
	for (int32 Tab = 0; Tab < 11; ++Tab)
	{
		TestEqual(*FString::Printf(TEXT("tab %d row count"), Tab), TabRows[Tab], ExpectedTabRows[Tab]);
		TestEqual(*FString::Printf(TEXT("tab %d pos max"), Tab), TabPosMax[Tab], ExpectedPosMax[Tab]);
	}
	TestEqual(TEXT("no duplicate Pos inside a tab"), DuplicateTabPositions, 0);
	TestEqual(TEXT("11 distinct tab names"), TabNames.Num(), 11);
	TestEqual(TEXT("every TabName has its measured literal length"), BadTabNameLengths, 0);

	TestEqual(TEXT("CashPrice > 0 on 290 rows"), CashPriceRows, 290);
	TestEqual(TEXT("CouponPrice > 0 on 78 rows"), CouponPriceRows, 78);
	TestEqual(TEXT("every row has exactly one positive price"), BadPriceRows, 0);
	TestEqual(TEXT("leading CashId digit agrees with the price column"), BadLeadingDigitRows, 0);
	TestEqual(TEXT("OriginalPrice is 0 on every row"), NonZeroOriginalPrice, 0);
	TestEqual(TEXT("BuyRight is 0 on every row"), NonZeroBuyRight, 0);
	TestEqual(TEXT("350 rows have LimitKind == 0"), LimitZeroPairs, 350);
	TestEqual(TEXT("18 rows carry a purchase limit"), LimitNonZeroPairs, 18);
	TestEqual(TEXT("LimitKind zero iff LimitCount zero"), BadLimitPairs, 0);
	TestEqual(TEXT("LimitKind values stay inside 0/1/3/9"), BadLimitKindRows, 0);
	TestEqual(TEXT("LimitCount values stay inside 0/1/3/5/10/20"), BadLimitCountRows, 0);

	TestEqual(TEXT("all 368 ItemIdx values resolve in DT_Item"), ItemRefsResolved, 368);
	TestEqual(TEXT("315 distinct ItemIdx values"), ItemRefs.Num(), 315);
	TestEqual(TEXT("NameLine1 is a prefix of the item DisplayName on 368 rows"), Name1PrefixRows, 368);
	TestEqual(TEXT("NameLine1 equals the item DisplayName on 65 rows"), Name1EqualRows, 65);
	TestEqual(TEXT("NameLine1 + NameLine2 equals the item DisplayName on 292 rows"), Name1Name2EqualRows, 292);
	TestEqual(TEXT("NameLine1 + NameLine2 (dropping NONE) equals the item DisplayName on 331 rows"), Name1OptionalName2EqualRows, 331);
	TestEqual(TEXT("NameLine2 is literal NONE on 39 rows"), Name2NoneRows, 39);
	return true;
}

// LXJ-617: the C++ reader is filled from DT_DealCashItem, keeps a deterministic (TabIndex, Pos)
// order and exposes both the CashId and the per-tab position lookup.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJDealCashItemReaderTest, "LingXuJie.DealCashItem.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJDealCashItemReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 368 rows"), LXJDealCashItems::All().Num(), 368);
	if (LXJDealCashItems::All().Num() == 368)
	{
		const FLXJDealCashItemDef& First = LXJDealCashItems::All()[0];
		TestEqual(TEXT("first row is tab 0 pos 0 CashId 160966001"), First.CashId, 160966001);
		TestEqual(TEXT("first row TabIndex"), First.TabIndex, 0);
		TestEqual(TEXT("first row Pos"), First.Pos, 0);
		const FLXJDealCashItemDef& Last = LXJDealCashItems::All()[367];
		TestEqual(TEXT("last row is tab 10 pos 35 CashId 260780001"), Last.CashId, 260780001);
		TestEqual(TEXT("last row TabIndex"), Last.TabIndex, 10);
		TestEqual(TEXT("last row Pos"), Last.Pos, 35);

		bool bAscending = true;
		bool bLookupsMatch = true;
		for (int32 Index = 0; Index < LXJDealCashItems::All().Num(); ++Index)
		{
			const FLXJDealCashItemDef& Def = LXJDealCashItems::All()[Index];
			if (Index > 0)
			{
				const FLXJDealCashItemDef& Prev = LXJDealCashItems::All()[Index - 1];
				if (Prev.TabIndex > Def.TabIndex
					|| (Prev.TabIndex == Def.TabIndex && Prev.Pos >= Def.Pos))
				{
					bAscending = false;
				}
			}
			if (LXJDealCashItems::FindByCashId(Def.CashId) != &Def)
			{
				bLookupsMatch = false;
			}
			if (LXJDealCashItems::FindByTabAndPos(Def.TabIndex, Def.Pos) != &Def)
			{
				bLookupsMatch = false;
			}
		}
		TestTrue(TEXT("All() is strictly ascending by (TabIndex, Pos)"), bAscending);
		TestTrue(TEXT("both lookups return the same row for all 368 entries"), bLookupsMatch);
	}

	const FLXJDealCashItemDef* Opening = LXJDealCashItems::FindByCashId(160966001);
	if (TestNotNull(TEXT("160966001 exists"), Opening))
	{
		TestEqual(TEXT("160966001 cash price"), Opening->CashPrice, 2200);
		TestEqual(TEXT("160966001 coupon price"), Opening->CouponPrice, 0);
		TestEqual(TEXT("160966001 item"), Opening->ItemIdx, 60966);
		TestEqual(TEXT("160966001 count"), Opening->Count, 1);
		TestEqual(TEXT("160966001 limit kind"), Opening->LimitKind, 9);
		TestEqual(TEXT("160966001 limit count"), Opening->LimitCount, 1);
	}
	const FLXJDealCashItemDef* Coupon = LXJDealCashItems::FindByCashId(260969001);
	if (TestNotNull(TEXT("260969001 exists"), Coupon))
	{
		TestEqual(TEXT("260969001 cash price"), Coupon->CashPrice, 0);
		TestEqual(TEXT("260969001 coupon price"), Coupon->CouponPrice, 385);
		TestEqual(TEXT("260969001 item"), Coupon->ItemIdx, 60969);
		TestEqual(TEXT("260969001 tab"), Coupon->TabIndex, 0);
		TestEqual(TEXT("260969001 pos"), Coupon->Pos, 10);
		TestEqual(TEXT("260969001 limit kind"), Coupon->LimitKind, 1);
		TestEqual(TEXT("260969001 limit count"), Coupon->LimitCount, 1);
	}
	const FLXJDealCashItemDef* Hundred = LXJDealCashItems::FindByCashId(162196100);
	if (TestNotNull(TEXT("162196100 exists"), Hundred))
	{
		TestEqual(TEXT("162196100 count"), Hundred->Count, 100);
		TestEqual(TEXT("162196100 tab"), Hundred->TabIndex, 1);
		TestEqual(TEXT("162196100 pos"), Hundred->Pos, 6);
		TestEqual(TEXT("162196100 cash price"), Hundred->CashPrice, 53000);
		TestEqual(TEXT("162196100 limit kind"), Hundred->LimitKind, 1);
		TestEqual(TEXT("162196100 limit count"), Hundred->LimitCount, 20);
	}
	const FLXJDealCashItemDef* LastRow = LXJDealCashItems::FindByCashId(260780001);
	if (TestNotNull(TEXT("260780001 exists"), LastRow))
	{
		TestEqual(TEXT("260780001 tab"), LastRow->TabIndex, 10);
		TestEqual(TEXT("260780001 pos"), LastRow->Pos, 35);
		TestEqual(TEXT("260780001 item"), LastRow->ItemIdx, 60780);
		TestEqual(TEXT("260780001 coupon price"), LastRow->CouponPrice, 1134);
		TestTrue(TEXT("260780001 NameLine2 is NONE"), LastRow->NameLine2 == TEXT("NONE"));
	}
	const FLXJDealCashItemDef* TabEnd = LXJDealCashItems::FindByTabAndPos(0, 13);
	if (TestNotNull(TEXT("tab 0 pos 13 exists"), TabEnd))
	{
		TestEqual(TEXT("tab 0 pos 13 is CashId 260626001"), TabEnd->CashId, 260626001);
		TestEqual(TEXT("tab 0 pos 13 coupon price"), TabEnd->CouponPrice, 245);
	}
	const FLXJDealCashItemDef* Highest = LXJDealCashItems::FindByTabAndPos(7, 84);
	if (TestNotNull(TEXT("tab 7 pos 84 exists"), Highest))
	{
		TestEqual(TEXT("tab 7 pos 84 is CashId 261100001"), Highest->CashId, 261100001);
		TestEqual(TEXT("tab 7 pos 84 coupon price"), Highest->CouponPrice, 795);
	}
	const FLXJDealCashItemDef* TabFourStart = LXJDealCashItems::FindByTabAndPos(4, 0);
	if (TestNotNull(TEXT("tab 4 pos 0 exists"), TabFourStart))
	{
		TestEqual(TEXT("tab 4 pos 0 is CashId 160100001"), TabFourStart->CashId, 160100001);
		TestEqual(TEXT("tab 4 pos 0 cash price"), TabFourStart->CashPrice, 140);
	}

	TestTrue(TEXT("CashId 999999999 is not found"), LXJDealCashItems::FindByCashId(999999999) == nullptr);
	TestTrue(TEXT("CashId 0 is not found"), LXJDealCashItems::FindByCashId(0) == nullptr);
	TestTrue(TEXT("CashId -1 is not found"), LXJDealCashItems::FindByCashId(-1) == nullptr);
	TestTrue(TEXT("tab index 11 is not found"), LXJDealCashItems::FindByTabAndPos(11, 0) == nullptr);
	TestTrue(TEXT("declared-but-unused pos 149 is not found"), LXJDealCashItems::FindByTabAndPos(0, 149) == nullptr);
	TestTrue(TEXT("negative pos is not found"), LXJDealCashItems::FindByTabAndPos(0, -1) == nullptr);
	TestTrue(TEXT("tab 1 pos 7 is beyond its max pos 6"), LXJDealCashItems::FindByTabAndPos(1, 7) == nullptr);
	TestTrue(TEXT("tab 0 pos 14 is beyond its max pos 13"), LXJDealCashItems::FindByTabAndPos(0, 14) == nullptr);
	TestTrue(TEXT("tab -1 is not found"), LXJDealCashItems::FindByTabAndPos(-1, 0) == nullptr);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
