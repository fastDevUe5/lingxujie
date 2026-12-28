// Authoritative siege war map info reader (LXJ-633).
//
// Reads /Game/Data/DT_SiegeWarMapInfo (official UDataTable asset imported from the fixed CN2025
// client's Resource/SiegeWarMapInfo.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 5 rows are the source's literal
// #VILLAGEMAP / integer triples (MapId is the row key); the meaning of every field is not
// interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJSiegeWarMapInfoDef
{
	/** Directive token without the leading '#': VILLAGEMAP on all 5 rows. Meaning NOT interpreted. */
	FString Directive;

	/** Second tab token: 2 on all 5 rows. Meaning NOT interpreted. */
	int32 Kind = 0;

	/** Third tab token (also the row name): 1 / 6 / 7 / 12 / 17. Semantics NOT proven. */
	int32 MapId = 0;

	/** Fourth tab token: 5 on all 5 rows. Meaning and unit NOT interpreted. */
	int32 Value = 0;
};

namespace LXJSiegeWarMapInfos
{
	/**
	 * All 5 client rows in ascending MapId order (1, 6, 7, 12, 17), built once from
	 * DT_SiegeWarMapInfo.
	 */
	const TArray<FLXJSiegeWarMapInfoDef>& All();

	/** Looks a row up by its exact MapId; nullptr when missing. */
	const FLXJSiegeWarMapInfoDef* FindByMapId(int32 MapId);
}
