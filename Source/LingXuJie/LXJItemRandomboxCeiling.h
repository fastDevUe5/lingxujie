// Authoritative client ItemRandomboxCeiling reader (LXJ-654).
//
// Reads /Game/Data/DT_ItemRandomboxCeiling (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/ItemRandomboxCeiling.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 5 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJItemRandomboxCeilingDef
{
	/** LineNumber */
	int32 LineNumber = 0;

	/** Directive */
	FString Directive;

	/** Arg1 */
	int32 Arg1 = 0;

	/** Arg2 */
	int32 Arg2 = 0;

	/** Arg3 */
	int32 Arg3 = 0;

	/** Arg4 */
	int32 Arg4 = 0;
};

namespace LXJItemRandomboxCeilings
{
	/**
	 * All 5 client rows in ascending LineNumber order.
	 * Built once from the DT_ItemRandomboxCeiling table.
	 */
	const TArray<FLXJItemRandomboxCeilingDef>& All();

	/** Looks a row up by its LineNumber; nullptr when missing or out of range. */
	const FLXJItemRandomboxCeilingDef* FindByLineNumber(int32 LineNumber);
}
