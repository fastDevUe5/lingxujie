// Authoritative full moon rate reader (LXJ-632).
//
// Reads /Game/Data/DT_FullMoonRate (official UDataTable asset imported from the fixed CN2025
// client's Resource/FullMoonRate.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 3 rows are the source's literal
// #directive / integer pairs (Key without the leading '#' is the row key); the meaning and unit
// are not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJFullMoonRateDef
{
	/** Directive key without the leading '#': DUN / CHINESECAKE / NOTHING (row name). */
	FString Key;

	/** Bare integer value as written in the source line. Meaning and unit NOT interpreted. */
	int32 Value = 0;
};

namespace LXJFullMoonRates
{
	/**
	 * All 3 client rows in source file order (DUN, CHINESECAKE, NOTHING), built once from
	 * DT_FullMoonRate.
	 */
	const TArray<FLXJFullMoonRateDef>& All();

	/**
	 * Looks a row up by its exact Key (no leading '#', compared with ESearchCase::CaseSensitive);
	 * nullptr when missing.
	 */
	const FLXJFullMoonRateDef* FindByKey(const FString& Key);
}
