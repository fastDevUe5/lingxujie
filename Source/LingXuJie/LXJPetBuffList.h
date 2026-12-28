// Authoritative pet buff list reader (LXJ-623).
//
// Reads /Game/Data/DT_PetBuffList (official UDataTable asset imported from the fixed CN2025 client's
// Resource/PetBuffList.bin by Tools/authoritative_tables.py).  A missing table is reported once and
// returns an empty catalog / null.  The 564 data rows are literal 6-integer lines (EntryId,
// EntryIdCopy, GroupId, Value1, Value2, Flag); the column meanings are not interpreted and no
// prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJPetBuffListDef
{
	/** Client line field 0: unique row id, 1..564 consecutive ascending. */
	int32 EntryId = 0;

	/** Client line field 1: equals EntryId on all 564 rows. */
	int32 EntryIdCopy = 0;

	/** Client line field 2: literal group code (31 distinct values 1..29,32,33). */
	int32 GroupId = 0;

	/** Client line field 3: literal integer (25 distinct values 3..100). */
	int32 Value1 = 0;

	/** Client line field 4: literal integer (100 distinct values 2..140). */
	int32 Value2 = 0;

	/** Client line field 5: literal flag (0 on all 564 rows). */
	int32 Flag = 0;
};

namespace LXJPetBuffList
{
	/** All 564 client rows sorted by EntryId ascending. Built once from DT_PetBuffList. */
	const TArray<FLXJPetBuffListDef>& All();

	/** Looks a row up by its EntryId; nullptr when missing. */
	const FLXJPetBuffListDef* FindByEntryId(int32 EntryId);
}
