// Authoritative client SkinSelectItemList reader (LXJ-651).
//
// Reads /Game/Data/DT_SkinSelectItemList (official UDataTable asset imported from the fixed
// CN2025 client's Resource/SkinSelectItemList.bin by Tools/authoritative_tables.py). A missing
// table is reported once and returns an empty catalog / null. The table has 24 rows
// (Index 1..24), each with a Korean SkinName literal, LimitLevel and EquipItem1..3. The column
// meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJSkinSelectItemListDef
{
	/** Source column 0: skin set index 1..24 (also the row name). Meaning NOT interpreted. */
	int32 Index = 0;

	/** Source column 1: Korean skin set name literal (contains '^s'). Meaning NOT interpreted. */
	FString SkinName;

	/** Source column 2: candidate level limit (1, 6, ..., 66). Meaning NOT interpreted. */
	int32 LimitLevel = 0;

	/** Source column 3: candidate equipment item id 1. Meaning NOT interpreted. */
	int32 EquipItem1 = 0;

	/** Source column 4: candidate equipment item id 2. Meaning NOT interpreted. */
	int32 EquipItem2 = 0;

	/** Source column 5: candidate equipment item id 3. Meaning NOT interpreted. */
	int32 EquipItem3 = 0;
};

namespace LXJSkinSelectItemLists
{
	/**
	 * All 24 client rows in ascending Index order (source order).
	 * Built once from the DT_SkinSelectItemList table.
	 */
	const TArray<FLXJSkinSelectItemListDef>& All();

	/** Looks a row up by its index; nullptr when missing or out of range. */
	const FLXJSkinSelectItemListDef* FindByIndex(int32 Index);
}
