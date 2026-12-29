// Authoritative client EffectList reader (LXJ-654).
//
// Reads /Game/Data/DT_EffectList (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/EffectList.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 130 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJEffectListDef
{
	/** EntryIndex */
	int32 EntryIndex = 0;

	/** EffectFile */
	FString EffectFile;
};

namespace LXJEffectLists
{
	/**
	 * All 130 client rows in ascending EntryIndex order.
	 * Built once from the DT_EffectList table.
	 */
	const TArray<FLXJEffectListDef>& All();

	/** Looks a row up by its EntryIndex; nullptr when missing or out of range. */
	const FLXJEffectListDef* FindByEntryIndex(int32 EntryIndex);
}
