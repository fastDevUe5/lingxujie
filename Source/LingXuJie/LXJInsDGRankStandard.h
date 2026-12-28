// Authoritative instant dungeon rank standard reader (LXJ-631).
//
// Reads /Game/Data/DT_InsDGRankStandard (official UDataTable asset imported from the fixed CN2025
// client's Resource/InsDungeonScript/InsDGRankStandard.bin by Tools/authoritative_tables.py). A
// missing table is reported once and returns an empty catalog / null. The 9 rows are the source's
// literal tab-separated integers (EntryId 1..9 is the row key); the column semantics are not
// interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJInsDGRankStandardDef
{
	/** Tab field 0 (1..9 consecutive), row name in decimal. */
	int32 EntryId = 0;

	/** Tab field 1: 720000..2400000; rows 6-9 repeat row 1. Meaning and unit NOT interpreted. */
	int32 Value1 = 0;

	/** Tab field 2: 780000..2800000; rows 6-9 repeat row 1. Meaning and unit NOT interpreted. */
	int32 Value2 = 0;

	/** Tab field 3: 900000..3200000; rows 6-9 repeat row 1. Meaning and unit NOT interpreted. */
	int32 Value3 = 0;

	/** Tab field 4: 1000000..3500000; rows 6-9 repeat row 1. Meaning and unit NOT interpreted. */
	int32 Value4 = 0;

	/** Tab field 5: 100..900; rows 6-9 repeat row 1. Meaning and unit NOT interpreted. */
	int32 Value5 = 0;

	/** Tab field 6: 90..650; rows 6-9 repeat row 1. Meaning and unit NOT interpreted. */
	int32 Value6 = 0;

	/** Tab field 7: 80..600; rows 6-9 repeat row 1. Meaning and unit NOT interpreted. */
	int32 Value7 = 0;

	/** Tab field 8: 60..500; rows 6-9 repeat row 1. Meaning and unit NOT interpreted. */
	int32 Value8 = 0;
};

namespace LXJInsDGRankStandards
{
	/** All 9 client rows sorted by EntryId ascending. Built once from DT_InsDGRankStandard. */
	const TArray<FLXJInsDGRankStandardDef>& All();

	/** Looks a row up by its EntryId; nullptr when missing. */
	const FLXJInsDGRankStandardDef* FindByEntryId(int32 EntryId);
}
