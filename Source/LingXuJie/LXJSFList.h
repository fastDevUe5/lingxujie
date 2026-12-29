// Authoritative client SFList reader (LXJ-655).
//
// Reads /Game/Data/DT_SFList (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/SFList.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 1338 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJSFListDef
{
	/** EntryIndex */
	int32 EntryIndex = 0;

	/** Value1 */
	int32 Value1 = 0;

	/** Value2 */
	int32 Value2 = 0;

	/** Value3 */
	int32 Value3 = 0;
};

namespace LXJSFLists
{
	/**
	 * All 1338 client rows in ascending EntryIndex order.
	 * Built once from the DT_SFList table.
	 */
	const TArray<FLXJSFListDef>& All();

	/** Looks a row up by its EntryIndex; nullptr when missing or out of range. */
	const FLXJSFListDef* FindByEntryIndex(int32 EntryIndex);
}
