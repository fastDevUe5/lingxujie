// Authoritative cash shop item reader (LXJ-617).
//
// Reads /Game/Data/DT_DealCashItem (official UDataTable asset imported from the fixed CN2025
// client's Resource/DealCashItem_N.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 368 rows are literal cash shop entries
// (CashID, tab index/name, pos, ItemIdx, Count, display lines, prices, limit fields); the tab
// wrapper formatting and the limit/position semantics are not interpreted and no prototype
// behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJDealCashItemDef
{
	/** Client line field 1: the cash shop row id (also the decimal row name). */
	int32 CashId = 0;

	/** Client #TAB block index (0..10). */
	int32 TabIndex = 0;

	/** Client #TAB label kept literally. */
	FString TabName;

	/** Position inside the tab; unique within each tab. */
	int32 Pos = 0;

	/** ItemList id; resolves in DT_Item. */
	int32 ItemIdx = 0;

	/** Stack size of one purchase. */
	int32 Count = 0;

	/** Client line field 5: display line 1. */
	FString NameLine1;

	/** Client line field 6: display line 2 (literal "NONE" on 39 rows). */
	FString NameLine2;

	/** Client line field 7: cash price. */
	int32 CashPrice = 0;

	/** Client line field 8: coupon price. */
	int32 CouponPrice = 0;

	/** Client line field 9: 0 on all rows (meaning NOT proven). */
	int32 OriginalPrice = 0;

	/** Client line field 10: 0 on all rows (meaning NOT proven). */
	int32 BuyRight = 0;

	/** Client line field 11: purchase-limit kind. */
	int32 LimitKind = 0;

	/** Client line field 12: purchase-limit count. */
	int32 LimitCount = 0;
};

namespace LXJDealCashItems
{
	/** All 368 client rows sorted by (TabIndex, Pos), built once from DT_DealCashItem. */
	const TArray<FLXJDealCashItemDef>& All();

	/** Looks a row up by its CashId; nullptr when the row or the table is missing. */
	const FLXJDealCashItemDef* FindByCashId(int32 CashId);

	/** Looks a row up by its tab index and position inside that tab; nullptr when missing. */
	const FLXJDealCashItemDef* FindByTabAndPos(int32 TabIndex, int32 Pos);
}
