// Authoritative client light.cfg reader (LXJ-662).
//
// Reads /Game/Data/DT_LightCfg (official UDataTable asset imported from the fixed CN2025
// client's Resource/Client/light.cfg by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The table has 16 rows; no decompiled reader
// was found, so what Value1..Value4 drive is NOT interpreted and no prototype behaviour reads
// this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJLightCfgDef
{
	/** Row name = decimal EntryIndex 0..15 */
	FString Name = TEXT("");

	/** Derived EntryIndex = 0-based data row order after the 'total' header line (0..15) */
	int32 EntryIndex = 0;

	/** Literal first integer token of the row; meaning NOT interpreted */
	int32 Value1 = 0;

	/** Literal second integer token of the row; meaning NOT interpreted */
	int32 Value2 = 0;

	/** Literal third integer token of the row; meaning NOT interpreted */
	int32 Value3 = 0;

	/** Literal fourth integer token of the row; meaning NOT interpreted */
	int32 Value4 = 0;
};

namespace LXJLightCfgs
{
	/**
	 * All 16 client rows in ascending EntryIndex order.
	 * Built once from the DT_LightCfg table.
	 */
	const TArray<FLXJLightCfgDef>& All();

	/** Looks a row up by its EntryIndex; nullptr when missing or out of range. */
	const FLXJLightCfgDef* FindByEntryIndex(int32 EntryIndex);
}
