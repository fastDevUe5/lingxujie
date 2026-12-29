// Authoritative client FilterWord reader (LXJ-656).
//
// Reads /Game/Data/DT_FilterWord (official UDataTable asset imported from the fixed
// CN2025 client's Resource/FilterWord.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 9872 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJFilterWordDef
{
	/** Derived EntryIndex = 0-based line order (0..9871) */
	int32 EntryIndex = 0;

	/** Authoritative Word = word line verbatim (not stripped) */
	FString Word = TEXT("");


};

namespace LXJFilterWords
{
	/**
	 * All 9872 client rows in ascending EntryIndex order.
	 * Built once from the DT_FilterWord table.
	 */
	const TArray<FLXJFilterWordDef>& All();

	/** Looks a row up by its EntryIndex; nullptr when missing or out of range. */
	const FLXJFilterWordDef* FindByEntryIndex(int32 EntryIndex);
}
