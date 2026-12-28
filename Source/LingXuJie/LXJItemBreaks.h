// Authoritative item break reader (LXJ-621).
//
// Reads /Game/Data/DT_ItemBreak (official UDataTable asset imported from the fixed CN2025 client's
// Resource/itembreak.bin by Tools/authoritative_tables.py).  A missing table is reported once and
// returns an empty catalog / null.  The 204 rows are literal 5-field lines (ItemId, Kind, Amount,
// TargetItemId, TargetAmount); the column meanings are not interpreted and no prototype behaviour
// reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJItemBreakDef
{
	/** Client line field 0: unique row item id. */
	int32 ItemId = 0;

	/** Client line field 1: literal kind value (1 on all 204 rows). */
	int32 Kind = 0;

	/** Client line field 2: literal amount (equals TargetAmount on all rows). */
	int32 Amount = 0;

	/** Client line field 3: target item id. */
	int32 TargetItemId = 0;

	/** Client line field 4: target amount (equals Amount on all rows). */
	int32 TargetAmount = 0;
};

namespace LXJItemBreaks
{
	/** All 204 client rows sorted by ItemId ascending. Built once from DT_ItemBreak. */
	const TArray<FLXJItemBreakDef>& All();

	/** Looks a row up by its ItemId; nullptr when missing. */
	const FLXJItemBreakDef* FindByItemId(int32 ItemId);

	/**
	 * All rows whose TargetItemId equals the argument, sorted by ItemId ascending; empty when
	 * the target is unknown.
	 */
	TArray<FLXJItemBreakDef> FindByTargetItemId(int32 TargetItemId);
}
