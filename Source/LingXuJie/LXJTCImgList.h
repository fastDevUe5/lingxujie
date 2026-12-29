// Authoritative client TCImgList reader (LXJ-655).
//
// Reads /Game/Data/DT_TCImgList (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/TCImgList.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 254 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJTCImgListDef
{
	/** EntryIndex */
	int32 EntryIndex = 0;

	/** IdCount */
	int32 IdCount = 0;

	/** Id1 */
	int32 Id1 = 0;

	/** Id2 */
	int32 Id2 = 0;

	/** Id3 */
	int32 Id3 = 0;

	/** Id4 */
	int32 Id4 = 0;

	/** Id5 */
	int32 Id5 = 0;

	/** Id6 */
	int32 Id6 = 0;

	/** Id7 */
	int32 Id7 = 0;

	/** Id8 */
	int32 Id8 = 0;

	/** Id9 */
	int32 Id9 = 0;

	/** Id10 */
	int32 Id10 = 0;

	/** Id11 */
	int32 Id11 = 0;

	/** Id12 */
	int32 Id12 = 0;

	/** Id13 */
	int32 Id13 = 0;

	/** Id14 */
	int32 Id14 = 0;

	/** Id15 */
	int32 Id15 = 0;

	/** Id16 */
	int32 Id16 = 0;

	/** Id17 */
	int32 Id17 = 0;

	/** Id18 */
	int32 Id18 = 0;

	/** Id19 */
	int32 Id19 = 0;

	/** Id20 */
	int32 Id20 = 0;

	/** Id21 */
	int32 Id21 = 0;

	/** Id22 */
	int32 Id22 = 0;

	/** Id23 */
	int32 Id23 = 0;

	/** Id24 */
	int32 Id24 = 0;

	/** Id25 */
	int32 Id25 = 0;

	/** Value1 */
	int32 Value1 = 0;

	/** Value2 */
	int32 Value2 = 0;

	/** Value3 */
	int32 Value3 = 0;
};

namespace LXJTCImgLists
{
	/**
	 * All 254 client rows in ascending EntryIndex order.
	 * Built once from the DT_TCImgList table.
	 */
	const TArray<FLXJTCImgListDef>& All();

	/** Looks a row up by its EntryIndex; nullptr when missing or out of range. */
	const FLXJTCImgListDef* FindByEntryIndex(int32 EntryIndex);
}
