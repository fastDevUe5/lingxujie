// Authoritative client MotionList reader (LXJ-654).
//
// Reads /Game/Data/DT_MotionList (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/motionList.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 2 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJMotionListDef
{
	/** EntryIndex */
	int32 EntryIndex = 0;

	/** LeadingValue */
	int32 LeadingValue = 0;

	/** FileName */
	FString FileName;
};

namespace LXJMotionLists
{
	/**
	 * All 2 client rows in ascending EntryIndex order.
	 * Built once from the DT_MotionList table.
	 */
	const TArray<FLXJMotionListDef>& All();

	/** Looks a row up by its EntryIndex; nullptr when missing or out of range. */
	const FLXJMotionListDef* FindByEntryIndex(int32 EntryIndex);
}
