// Authoritative client hideitemlock reader (LXJ-653).
//
// Reads /Game/Data/DT_HideItemLock (official UDataTable asset imported from the fixed
// CN2025 client's Resource/hideitemlock.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 22 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJHideItemLockDef
{
	/** Source line literal decimal item id (also the row name). Meaning NOT interpreted. */
	int32 ItemId = 0;
};

namespace LXJHideItemLocks
{
	/**
	 * All 22 client rows in ascending ItemId order (source order).
	 * Built once from the DT_HideItemLock table.
	 */
	const TArray<FLXJHideItemLockDef>& All();

	/** Looks a row up by its ItemId; nullptr when missing or out of range. */
	const FLXJHideItemLockDef* FindByItemId(int32 ItemId);
}
