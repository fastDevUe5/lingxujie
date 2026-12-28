// Authoritative AvatarEquip reader (LXJ-638).
//
// Reads /Game/Data/DT_AvatarEquip (official UDataTable asset imported from the fixed CN2025
// client's Resource/AvatarEquip.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 1745 rows carry all 26 literal integer
// columns: ItemId (which is the row name, every one a DT_Item row) and Value1..Value25, whose
// meaning is not proven. No prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJAvatarEquipDef
{
	/** Column 0 (also the row name): ItemId 51107..65334, 1745 distinct. */
	int32 ItemId = 0;
	/** Columns 1..25: literal integer tokens; meaning NOT interpreted. */
	int32 Value1 = 0;
	int32 Value2 = 0;
	int32 Value3 = 0;
	int32 Value4 = 0;
	int32 Value5 = 0;
	int32 Value6 = 0;
	int32 Value7 = 0;
	int32 Value8 = 0;
	int32 Value9 = 0;
	int32 Value10 = 0;
	int32 Value11 = 0;
	int32 Value12 = 0;
	int32 Value13 = 0;
	int32 Value14 = 0;
	int32 Value15 = 0;
	int32 Value16 = 0;
	int32 Value17 = 0;
	int32 Value18 = 0;
	int32 Value19 = 0;
	int32 Value20 = 0;
	int32 Value21 = 0;
	int32 Value22 = 0;
	int32 Value23 = 0;
	int32 Value24 = 0;
	int32 Value25 = 0;
};

namespace LXJAvatarEquips
{
	/**
	 * All 1745 client rows in ascending ItemId order (51107..65334), built once from
	 * DT_AvatarEquip.
	 */
	const TArray<FLXJAvatarEquipDef>& All();

	/** Looks a row up by its exact ItemId; nullptr when missing. */
	const FLXJAvatarEquipDef* FindByItemId(int32 ItemId);
}
