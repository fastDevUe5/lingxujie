// Authoritative unique item option list reader (LXJ-627).
//
// Reads /Game/Data/DT_UniqueItemOptionList (official UDataTable asset imported from the fixed
// CN2025 client's Resource/UniqueItemOptionList.bin by Tools/authoritative_tables.py).  A missing
// table is reported once and returns an empty catalog / null.  The 411 data rows are literal
// 20-field lines (2 text columns + 18 integers); the column meanings are not interpreted and no
// prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJUniqueItemOptionDef
{
	/** Client line field 0: unique row id, 37500..65168 ascending. */
	int32 OptionId = 0;

	/** Client line field 1: literal file name text (47 distinct). */
	FString ModelFile;

	/** Client line field 2: literal file name text (47 distinct). */
	FString WorldModelFile;

	/** Client line field 3: literal integer 0/1. */
	int32 Flag1 = 0;

	/** Client line field 4: literal integer 0/1. */
	int32 Flag2 = 0;

	/** Client line field 5: literal integer, 0 on 339 rows. */
	int32 MixBaseId = 0;

	/** Client line field 6: literal integer -50..300. */
	int32 Value1 = 0;

	/** Client line field 7: literal integer -50..150. */
	int32 Value2 = 0;

	/** Client line field 8: literal integer 0..25. */
	int32 Value3 = 0;

	/** Client line field 9: literal integer -35..50. */
	int32 Value4 = 0;

	/** Client line field 10: literal integer -9..10. */
	int32 Value5 = 0;

	/** Client line field 11: literal integer -6..7. */
	int32 Value6 = 0;

	/** Client line field 12: literal integer -8..10. */
	int32 Value7 = 0;

	/** Client line field 13: literal integer -8..10. */
	int32 Value8 = 0;

	/** Client line field 14: literal integer, 0 on all rows. */
	int32 Value9 = 0;

	/** Client line field 15: literal integer -35..50. */
	int32 Value10 = 0;

	/** Client line field 16: literal integer -12..15. */
	int32 Value11 = 0;

	/** Client line field 17: literal integer, 0 on all rows. */
	int32 Value12 = 0;

	/** Client line field 18: literal integer 0..5. */
	int32 Value13 = 0;

	/** Client line field 19: literal integer 0..200. */
	int32 Value14 = 0;
};

namespace LXJUniqueItemOptions
{
	/** All 411 client rows sorted by OptionId ascending. Built once from DT_UniqueItemOptionList. */
	const TArray<FLXJUniqueItemOptionDef>& All();

	/** Looks a row up by its OptionId; nullptr when missing. */
	const FLXJUniqueItemOptionDef* FindByOptionId(int32 OptionId);
}
