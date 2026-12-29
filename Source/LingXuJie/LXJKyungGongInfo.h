// Authoritative client KyungGongInfo reader (LXJ-654).
//
// Reads /Game/Data/DT_KyungGongInfo (official UDataTable asset imported from the fixed
// CN2025 client's Resource/KyungGongInfo.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 5 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJKyungGongInfoDef
{
	/** EntryId */
	int32 EntryId = 0;

	/** DisplayName */
	FString DisplayName;

	/** Value2 */
	int32 Value2 = 0;

	/** Value3 */
	int32 Value3 = 0;

	/** Value4 */
	int32 Value4 = 0;

	/** Value5 */
	int32 Value5 = 0;

	/** Value6 */
	int32 Value6 = 0;

	/** Value7 */
	int32 Value7 = 0;

	/** Value8 */
	int32 Value8 = 0;
};

namespace LXJKyungGongInfos
{
	/**
	 * All 5 client rows in ascending EntryId order.
	 * Built once from the DT_KyungGongInfo table.
	 */
	const TArray<FLXJKyungGongInfoDef>& All();

	/** Looks a row up by its EntryId; nullptr when missing or out of range. */
	const FLXJKyungGongInfoDef* FindByEntryId(int32 EntryId);
}
