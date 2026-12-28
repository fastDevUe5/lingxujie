// Authoritative tactic start info reader (LXJ-639).
//
// Reads /Game/Data/DT_TacticStartInfo (official UDataTable asset imported from the fixed CN2025
// client's Resource/tacticstartinfo.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 17 rows are the source's literal
// values (TacticId 2000..2016 is the row key); the column semantics are not interpreted and no
// prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJTacticStartInfoDef
{
	/** Column 0: 2000..2016, row name in decimal. */
	int32 TacticId = 0;

	/** Column 1: Korean name in CP949. */
	FString DisplayName;

	/** Column 2: integer 3..7; equals the number of non-zero pairs in PosX1..PosY6 plus one. */
	int32 MemberCount = 0;

	/** Column 3: constant 8000. */
	int32 Value3 = 0;

	/** Column 4: 14 distinct integers 0..295 (raw token has a trailing space on 16 rows). */
	int32 Value4 = 0;

	/** Column 5: 10 on 13 rows, 100 on row 2000, 200 on rows 2006/2012/2013. */
	int32 Value5 = 0;

	/** Column 6: jinNN_start.beff (NN = 01..17). */
	FString StartEffect;

	/** Column 7: equals TacticId on all 17 rows. */
	int32 TacticIdCopy = 0;

	/** Columns 8..19: six signed integer pairs (x then y), NOT interpreted. */
	int32 PosX1 = 0;
	int32 PosY1 = 0;
	int32 PosX2 = 0;
	int32 PosY2 = 0;
	int32 PosX3 = 0;
	int32 PosY3 = 0;
	int32 PosX4 = 0;
	int32 PosY4 = 0;
	int32 PosX5 = 0;
	int32 PosY5 = 0;
	int32 PosX6 = 0;
	int32 PosY6 = 0;
};

namespace LXJTacticStartInfos
{
	/** All 17 client rows sorted by TacticId ascending. Built once from DT_TacticStartInfo. */
	const TArray<FLXJTacticStartInfoDef>& All();

	/** Looks a row up by its TacticId; nullptr when missing. */
	const FLXJTacticStartInfoDef* FindByTacticId(int32 TacticId);
}
