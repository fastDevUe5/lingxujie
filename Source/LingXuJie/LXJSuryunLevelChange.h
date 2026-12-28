// Authoritative SuryunLevelChange reader (LXJ-635).
//
// Reads /Game/Data/DT_SuryunLevelChange (official UDataTable asset imported from the fixed CN2025
// client's Resource/SuryunLevelChange.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 96 rows are the source's literal 4
// integers per row (EntryId is the row key); the meaning of the columns and any consumer are not
// interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJSuryunLevelChangeDef
{
	/** Column 0 (also the row name): bare unsigned 5..100 consecutive ascending. */
	int32 EntryId = 0;
	/** Column 1: signed source literal -51..0; meaning NOT interpreted. */
	int32 Value1 = 0;
	/** Column 2: signed source literal -46..10; >= Value1 on every row; meaning NOT interpreted. */
	int32 Value2 = 0;
	/** Column 3: signed source literal -65..11; meaning NOT interpreted. */
	int32 Value3 = 0;
};

namespace LXJSuryunLevelChanges
{
	/**
	 * All 96 client rows in ascending EntryId order (5..100), built once from DT_SuryunLevelChange.
	 */
	const TArray<FLXJSuryunLevelChangeDef>& All();

	/** Looks a row up by its exact EntryId; nullptr when missing. */
	const FLXJSuryunLevelChangeDef* FindByEntryId(int32 EntryId);
}
