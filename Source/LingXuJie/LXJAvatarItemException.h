// Authoritative client AvatarItemException reader (LXJ-650).
//
// Reads /Game/Data/DT_AvatarItemException (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/AvatarItemException.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The catalog has the
// 19 effective client rows (ItemIndex + Kind); source line 20 (53226, 1) is dropped by the
// client loader's first-row-wins rule, so 53226 maps to Kind 0. The column meaning is not
// interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJAvatarItemExceptionDef
{
	/** Source column 0 (table key). Meaning NOT interpreted. */
	int32 ItemIndex = 0;

	/** Source column 1 (0 or 1). Meaning NOT interpreted. */
	int32 Kind = 0;
};

namespace LXJAvatarItemExceptions
{
	/**
	 * All 19 effective client rows in source order (first occurrence of each ItemIndex).
	 * Built once from the DT_AvatarItemException table.
	 */
	const TArray<FLXJAvatarItemExceptionDef>& All();

	/** Looks a row up by its item index; nullptr when missing or out of range. */
	const FLXJAvatarItemExceptionDef* FindByItemIndex(int32 ItemIndex);
}
