// Authoritative client PyogukListInfo reader (LXJ-653).
//
// Reads /Game/Data/DT_PyogukListInfo (official UDataTable asset imported from the fixed
// CN2025 client's Resource/PyogukListInfo.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 5 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJPyogukListInfoDef
{
	/** Source line token 0: literal canonical decimal (also the row name). Needs int64; meaning NOT interpreted. */
	int64 Value1 = 0;

	/** Source line token 1: literal canonical decimal. Meaning NOT interpreted. */
	int32 Value2 = 0;
};

namespace LXJPyogukListInfos
{
	/**
	 * All 5 client rows in ascending Value1 order (source order).
	 * Built once from the DT_PyogukListInfo table.
	 */
	const TArray<FLXJPyogukListInfoDef>& All();

	/** Looks a row up by its Value1; nullptr when missing or out of range. */
	const FLXJPyogukListInfoDef* FindByValue1(int64 Value1);
}
