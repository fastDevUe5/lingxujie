// Authoritative job skill reader (LXJ-625).
//
// Reads /Game/Data/DT_JobSkill (official UDataTable asset imported from the fixed CN2025
// client's Resource/Jobskill.bin by Tools/authoritative_tables.py).  A missing table is reported
// once and returns an empty catalog / null.  The 13 data rows are literal 14-field integer lines
// (EntryId, Value1 .. Value13); the column meanings are not interpreted and no prototype
// behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJJobSkillDef
{
	/** Client line field 0: unique row id, 1..13 consecutive ascending. */
	int32 EntryId = 0;

	/** Client line field 1: literal integer 60..100. */
	int32 Value1 = 0;

	/** Client line field 2: literal integer, 0 on every row. */
	int32 Value2 = 0;

	/** Client line field 3: literal integer 0..100. */
	int32 Value3 = 0;

	/** Client line field 4: literal integer, 0 on every row. */
	int32 Value4 = 0;

	/** Client line field 5: literal integer 0..100. */
	int32 Value5 = 0;

	/** Client line field 6: literal integer, 0 on every row. */
	int32 Value6 = 0;

	/** Client line field 7: literal integer, 0 on every row. */
	int32 Value7 = 0;

	/** Client line field 8: literal integer 0..100. */
	int32 Value8 = 0;

	/** Client line field 9: literal integer, 0 on every row. */
	int32 Value9 = 0;

	/** Client line field 10: literal integer, 0 on every row. */
	int32 Value10 = 0;

	/** Client line field 11: literal integer 0..90. */
	int32 Value11 = 0;

	/** Client line field 12: literal integer, 0 on every row. */
	int32 Value12 = 0;

	/** Client line field 13: literal integer 0..60. */
	int32 Value13 = 0;
};

namespace LXJJobSkill
{
	/** All 13 client rows sorted by EntryId ascending. Built once from DT_JobSkill. */
	const TArray<FLXJJobSkillDef>& All();

	/** Looks a row up by its EntryId; nullptr when missing. */
	const FLXJJobSkillDef* FindByEntryId(int32 EntryId);
}
