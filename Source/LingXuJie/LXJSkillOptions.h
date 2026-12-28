// Authoritative skill option list reader (LXJ-620).
//
// Reads /Game/Data/DT_SkillOptionList (official UDataTable asset imported from the fixed CN2025
// client's Resource/SkillOptionList.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 27 rows are literal option entries
// (OptionId, Tier, GroupId, Level, OptionSkillId and 4 (Attr, Value) pairs with zero-padded
// tails); the runtime meaning of the fields is not interpreted and no prototype behaviour reads
// this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJSkillOptionDef
{
	/** Client line field 0: the option row id (also the decimal row name). */
	int32 OptionId = 0;

	/** Client line field 1: Tier (1 on 9 rows, 2 on 18 rows). */
	int32 Tier = 0;

	/** Client line field 2: GroupId (1/3/4/11..15). */
	int32 GroupId = 0;

	/** Client line field 3: Level (1, 2 or 3). */
	int32 Level = 0;

	/** Client line field 4: OptionSkillId (10800..10826). */
	int32 OptionSkillId = 0;

	/** Client line field 5: Attr code of pair 1 (0 = unused). */
	int32 Attr1 = 0;

	/** Client line field 6: Value of pair 1. */
	float Value1 = 0.0f;

	/** Client line field 7: Attr code of pair 2 (0 = unused). */
	int32 Attr2 = 0;

	/** Client line field 8: Value of pair 2. */
	float Value2 = 0.0f;

	/** Client line field 9: Attr code of pair 3 (0 = unused). */
	int32 Attr3 = 0;

	/** Client line field 10: Value of pair 3. */
	float Value3 = 0.0f;

	/** Client line field 11: Attr code of pair 4 (0 = unused). */
	int32 Attr4 = 0;

	/** Client line field 12: Value of pair 4. */
	float Value4 = 0.0f;
};

namespace LXJSkillOptions
{
	/** All 27 client rows sorted by OptionId, built once from DT_SkillOptionList. */
	const TArray<FLXJSkillOptionDef>& All();

	/** Looks a row up by its OptionId; nullptr when the row or the table is missing. */
	const FLXJSkillOptionDef* FindByOptionId(int32 OptionId);

	/** Looks a row up by its OptionSkillId; nullptr when the row or the table is missing. */
	const FLXJSkillOptionDef* FindByOptionSkillId(int32 OptionSkillId);
}
