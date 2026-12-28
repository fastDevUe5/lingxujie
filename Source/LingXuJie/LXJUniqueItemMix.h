// Authoritative unique item mix reader (LXJ-626).
//
// Reads /Game/Data/DT_UniqueItemMixList (official UDataTable asset imported from the fixed CN2025
// client's Resource/UniqueItemMixList.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 126 data rows are literal 14-field
// integer lines; the column meanings are not interpreted and no prototype behaviour reads this
// catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJUniqueItemMixDef
{
	/** Client line field 0: unique row id, 37500..65095 ascending. */
	int32 ResultItemId = 0;

	/** Client line field 1: literal integer, 1 on every row. */
	int32 ResultCount = 0;

	/** Client line field 2: 18 values, 7 rows each. */
	int32 BaseItemId = 0;

	/** Client line field 3: literal integer, 1 on every row. */
	int32 BaseCount = 0;

	/** Client line field 4: equals ResultItemId + 1 on all rows. */
	int32 Item1Id = 0;

	/** Client line field 5: literal integer 10/15/20/25. */
	int32 Item1Count = 0;

	/** Client line field 6: literal integer 37505..65084. */
	int32 Item2Id = 0;

	/** Client line field 7: literal integer 24/30/32/38. */
	int32 Item2Count = 0;

	/** Client line field 8: literal integer 37509..65088. */
	int32 Item3Id = 0;

	/** Client line field 9: literal integer 24/26/30. */
	int32 Item3Count = 0;

	/** Client line field 10: literal integer 37513..65092. */
	int32 Item4Id = 0;

	/** Client line field 11: literal integer 21/23/25. */
	int32 Item4Count = 0;

	/** Client line field 12: literal integer 37517..65096. */
	int32 Item5Id = 0;

	/** Client line field 13: literal integer 1/2/3/4. */
	int32 Item5Count = 0;
};

namespace LXJUniqueItemMixes
{
	/** All 126 client rows sorted by ResultItemId ascending. Built once from DT_UniqueItemMixList. */
	const TArray<FLXJUniqueItemMixDef>& All();

	/** Looks a row up by its ResultItemId; nullptr when missing. */
	const FLXJUniqueItemMixDef* FindByResultItemId(int32 ResultItemId);
}
