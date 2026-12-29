// Authoritative client BRTList_N reader (LXJ-653).
//
// Reads /Game/Data/DT_BRTList_N (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/BRTList_N.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 5 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJBRTListNDef
{
	/** Source column 0 (derived): 0-based source line index 0..4 (also the row name). Meaning NOT interpreted. */
	int32 EntryIndex = 0;

	/** Source line literal text: one of 5 simplified-Chinese labels (GBK). Meaning NOT interpreted. */
	FString Label;
};

namespace LXJBRTListN
{
	/**
	 * All 5 client rows in ascending EntryIndex order (source order).
	 * Built once from the DT_BRTList_N table.
	 */
	const TArray<FLXJBRTListNDef>& All();

	/** Looks a row up by its EntryIndex; nullptr when missing or out of range. */
	const FLXJBRTListNDef* FindByEntryIndex(int32 EntryIndex);
}
